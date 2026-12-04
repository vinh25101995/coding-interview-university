# Tuần 13 — LLM mở và fine-tune LoRA

## Tổng quan tuần 13

Từ tuần 10 đến tuần 12, bạn tự viết GPT nhỏ, tự train và tự gắn RoPE, GQA, KV cache vào nó. Tuần 13 là điểm chuyển: từ đây bạn không train model từ đầu nữa mà dùng model mở có sẵn, đã được train trên hàng nghìn tỉ token. Việc của bạn là tải về, chạy được trên máy mình, đo nó chạy nhanh đến đâu, rồi dạy thêm cho nó một việc mới bằng LoRA. Ở Lab 9, bạn chạy một LLM mở trên MacBook và trên PC rồi so token/giây đo được với trần băng thông tính bằng tay; ở Lab 10, bạn fine-tune bằng LoRA trên Mac và QLoRA trên PC, rồi chấm model trước và sau trên cùng 50 câu. Những gì bạn viết ở tuần 12 không bỏ đi: chúng chính là các dòng bạn sẽ đọc trong `config.json` của model mở.

### Mục tiêu đo được

Cuối tuần, bạn làm được những việc sau mà không nhìn tài liệu:

1. Kể được năm họ model mở (Llama, Qwen, Gemma, Mistral, DeepSeek), mở model card và `config.json` của một model bất kỳ và chỉ ra số lớp, d\_model, số KV head, độ dài ngữ cảnh, kèm điều kiện giấy phép.
2. Phân biệt ba định dạng file: safetensors (weight gốc cho PyTorch và Hugging Face), GGUF (cho llama.cpp và Ollama, thường đã lượng tử hoá), MLX (cho Apple Silicon). Nói được mỗi công cụ Ollama, llama.cpp, MLX đọc định dạng nào.
3. Tính dung lượng weight theo số tham số × số byte mỗi tham số. Ví dụ model 8B: ở bf16 cần khoảng 8 · 10⁹ · 2 = 16 GB; ở Q8\_0 (8,5 bit/trọng số, tính cả scale) khoảng 8,5 GB; ở Q4 (quy ước tuần 12: khoảng 4,5 bit/trọng số, tính cả scale) khoảng 4,5 GB, chưa tính KV cache. Từ đó nói được model nào vừa card 8 GB, model nào vừa Mac 16 GB.
4. Tính trần token/giây khi sinh bằng băng thông bộ nhớ chia số byte weight phải đọc cho mỗi token. Với Llama-3.1-8B (8,03B) ở 4,5 bit, weight khoảng 4,52 GB: RTX 5060 (448 GB/s) có trần khoảng 448 / 4,52 ≈ 99 token/giây, M3 (100 GB/s) khoảng 100 / 4,52 ≈ 22,1 token/giây (cùng số với tuần 12). Giải thích vì sao số đo thật luôn thấp hơn trần.
5. Giải thích chat template: vì sao cùng một câu hỏi, gõ thẳng vào model và bọc đúng template cho ra câu trả lời khác nhau, và vì sao fine-tune với template này rồi chạy với template khác làm model trả lời sai.
6. Viết được công thức LoRA W' = W + (α/r)·B·A và đếm số tham số train: một ma trận 4096 × 4096 có 16.777.216 tham số, LoRA rank 16 chỉ thêm 16 · (4096 + 4096) = 131.072 tham số, tức khoảng 0,8%. Nói được rank, alpha, target modules đổi cái gì.
7. Giải thích vì sao khi SFT chỉ tính loss trên phần trả lời, không tính trên phần prompt, và kiểm tra được điều đó bằng cách in nhãn có giá trị -100.
8. Nói được QLoRA khác LoRA ở đâu: weight gốc nạp ở NF4 (4 bit) và đóng băng, chỉ adapter LoRA train ở bf16, nhờ đó vừa card 8 GB.
9. Lab 9: chạy Qwen2.5-1.5B-Instruct ở 4 bit trên cả hai máy (Mac: mlx-community/Qwen2.5-1.5B-Instruct-4bit bằng mlx-lm; PC: Ollama qwen2.5:1.5b, tùy chọn llama-bench Q4\_K\_M), ghi tốc độ prefill và decode, so với trần băng thông; đo thêm Q8\_0 nếu còn thời gian.
10. Lab 10: train một adapter LoRA bằng `mlx_lm.lora` trên Mac và một adapter QLoRA bằng TRL + PEFT trên PC, chấm 50 câu cho model gốc và model sau fine-tune, ghi điểm vào một bảng.

### Kiến thức cần có

| Cần biết | Học ở đâu | Dùng tuần này ở chỗ |
| --- | --- | --- |
| Đọc `config.json`: `num_hidden_layers`, `num_key_value_heads`, `rope_theta`, `hidden_act` | Tuần 12, Bài giảng 1 | Đọc model card và config của Llama, Qwen, Gemma, Mistral, DeepSeek |
| Quantization int8/int4, KV cache và công thức bộ nhớ | Tuần 12, Bài giảng 2 | Hiểu Q4, Q8 của GGUF; tính bộ nhớ khi chạy model mở; NF4 của QLoRA |
| bf16, số byte mỗi kiểu số | Tuần 11, Bài giảng 2 | Tính dung lượng weight và trần băng thông |
| Script bench token/giây | Tuần 11, Lab 7 và tuần 12, Lab 8b | Đo token/giây của model mở trong Lab 9 |
| Phép chiếu Q, K, V, O trong attention và MLP gate, up, down | Tuần 10 và tuần 12, Bài giảng 1 | Chọn target modules cho LoRA (`q_proj`, `v_proj`, ...) |
| Loss cross-entropy trên từng token | Tuần 10, Lab 5 | Che loss phần prompt khi SFT |
| Vòng lặp train, AdamW, learning rate, warmup | Tuần 8, tuần 10 Lab 5 | Chọn learning rate, số bước cho LoRA |
| Temperature, top-k, top-p | Tuần 12, Bài giảng 2 | Cố định tham số sinh khi chấm 50 câu |

Tuần này giả định bạn đã có Python và PyTorch chạy CUDA trên PC, Python chạy được trên Mac, và đủ chỗ trống trên ổ đĩa để tải vài model cỡ vài GB. Nếu chưa, cài xong trước buổi 2, vì tải model là bước tốn thời gian nhất của Lab 9.

### Bản đồ khái niệm

| Khái niệm tuần này | Nối từ tuần 12 | Dùng lại ở tuần 14 (RLHF, CAI, DPO) và sau |
| --- | --- | --- |
| Họ model mở, model card, giấy phép | RoPE, GQA, MoE, SwiGLU trong `model_modern.py` | Chọn model gốc để căn chỉnh bằng DPO |
| safetensors, GGUF, MLX | `state_dict` và checkpoint của Lab 5 | Lưu và nạp model sau căn chỉnh, đổi sang GGUF để chạy thử |
| Quantization Q4, Q8 | int8/int4 ở Bài giảng 2 | Nạp model gốc 4 bit để căn chỉnh trên card 8 GB |
| Ollama, llama.cpp, MLX | Hàm `generate` và KV cache của Lab 8b | Sinh câu trả lời để so sánh và chấm |
| Chat template | Tokenizer, token đặc biệt | Dữ liệu ưu tiên (prompt, câu tốt, câu kém) phải bọc đúng template |
| Trần băng thông | Token/giây có và không có KV cache | Ước lượng thời gian sinh dữ liệu và chấm |
| SFT, dữ liệu hội thoại | Train dự đoán token tiếp theo | SFT là bước đầu trước RLHF và DPO |
| Che loss phần prompt | Cross-entropy trên mọi token | DPO cũng chỉ tính log-xác suất trên phần trả lời |
| LoRA: rank, alpha, target modules | Ma trận Wq, Wk, Wv, Wo, gate, up, down | Train DPO bằng adapter LoRA; tắt adapter là có lại model tham chiếu |
| QLoRA (NF4) | Quantization int4 | DPO trên card 8 GB |
| Chấm 50 câu | Val loss so giữa các biến thể ở Lab 8a | Bộ câu chấm để so model SFT với model DPO |

### Lịch bốn buổi

| Buổi | Nội dung | Máy | Nguồn chính | Sản phẩm | Giờ |
| --- | --- | --- | --- | --- | --- |
| 1 | Bài giảng 1: họ model mở, safetensors/GGUF/MLX, Q4/Q8, Ollama/llama.cpp/MLX, chat template, trần băng thông. Tính tay dung lượng và trần token/giây cho vài model | MacBook | Bài giảng 1 | Bảng dung lượng ở bf16, Q8, Q4 và trần token/giây trên hai máy | 3 |
| 2 | Lab 9: tải và chạy một model mở trên Mac và PC, đo token/giây và bộ nhớ, thử có và không có chat template | MacBook + PC | Hướng dẫn Lab 9 | Bảng token/giây đo được so với trần, vài câu nhận xét | 3 |
| 3 | Bài giảng 2: SFT, dữ liệu hội thoại, che loss, LoRA, QLoRA, siêu tham số. Lab 10 phần đầu: chuẩn bị dữ liệu, train LoRA bằng `mlx_lm.lora` | MacBook | Bài giảng 2 + Hướng dẫn Lab 10 | File dữ liệu train/valid/test, adapter LoRA đầu tiên, log train loss và val loss | 3 |
| 4 | Lab 10 phần sau: QLoRA bằng TRL + PEFT, chấm 50 câu cho model gốc và hai adapter. Làm bài tập và câu hỏi tự kiểm tra, viết README | PC (QLoRA), MacBook (chấm, bài tập) | Hướng dẫn lab + mục Bài tập + Câu hỏi tự kiểm tra | Bảng điểm 50 câu, adapter QLoRA, README | 3 |

Mẹo phân bổ: bắt đầu tải model ngay đầu buổi 1, vì vài GB mỗi model có thể mất lâu. Ở Lab 9, đo token/giây với cùng prompt, cùng số token sinh và cùng mức lượng tử trên hai máy, và ghi riêng tốc độ đọc prompt với tốc độ sinh, vì chỉ tốc độ sinh mới bị trần băng thông chặn. Ở Lab 10, chấm model gốc trên 50 câu trước khi train, với tham số sinh cố định, để có mốc so sánh; chỉ đổi một siêu tham số mỗi lần.

### Sản phẩm nộp cuối tuần

- Bảng của buổi 1: dung lượng weight ở bf16, Q8, Q4 và trần token/giây trên RTX 5060 và M3 cho các model bạn chọn, tính bằng tay.
- Bảng của Lab 9: token/giây prefill và decode đo được trên hai máy, cột "Decode / trần", kèm vài câu giải thích chênh lệch.
- Ví dụ một câu hỏi chạy có và không có chat template, kèm câu trả lời của mỗi lần.
- Adapter LoRA (Mac) và adapter QLoRA (PC), kèm siêu tham số đã dùng: rank, alpha, target modules, learning rate, số bước.
- Bảng chấm 50 câu: điểm của model gốc, model sau LoRA, model sau QLoRA, kèm vài câu trả lời mẫu tốt lên và kém đi.
- README cho hai lab, đã commit lên repo.
- Lời giải bài tập và đáp án câu hỏi tự kiểm tra, tự chấm.

## Bài giảng 1 — Hệ sinh thái LLM mở: chọn model, đọc file, chạy và đo

Mục tiêu: tự chọn được một model mở vừa máy mình, biết file tải về chứa gì, chạy nó bằng llama.cpp, Ollama hoặc MLX, bọc câu hỏi đúng chat template, đo token/giây và gọi nó từ Python. Tuần 12 đã dạy phần lý thuyết: trần decode ≈ băng thông ÷ số byte trọng số (RTX 5060 448 GB/s, M3 100 GB/s), lượng tử hoá absmax/zero-point theo nhóm, GPTQ/AWQ/GGUF, và model 8B ở fp16/int8/int4 có vừa 8 GB không. Bài này không dạy lại các phần đó mà đi vào thực hành.

Mọi code dưới đây đã chạy trong sandbox (Linux, CPU 2 nhân, không GPU, không vào được Hugging Face). Vì vậy, để chạy llama.cpp thật, bài tự build llama.cpp (commit `0a1ef30`, 21/10/2026) và tạo một file GGUF **cùng hình dạng** với Qwen2.5-0.5B-Instruct (lấy từ `config.json` thật) nhưng trọng số ngẫu nhiên, dùng tokenizer và chat template thật của Qwen. Tốc độ và kích thước file vì thế giống model thật, còn chữ sinh ra là vô nghĩa. Phần MLX cần Mac nên chỉ ghi lệnh lấy từ README; bạn chạy chúng trong Lab 9. Model ví dụ xuyên suốt là họ Qwen2.5, khớp với Qwen2.5-1.5B-Instruct ở Bài giảng 2.

### 1. Các họ model mở và giấy phép

**Vì sao cần:** trên Hugging Face có hàng trăm nghìn model. Trước khi tải vài GB, bạn cần trả lời hai câu: model này có vừa máy không, và mình có được phép dùng nó cho việc mình định làm không. Câu thứ hai thường bị bỏ qua, cho đến khi sản phẩm sắp ra mắt.

**Trực giác:** "mở" có nhiều mức.

- **Open weights** (trọng số mở): bạn tải được trọng số và chạy được, nhưng dữ liệu train và code train không công bố, và giấy phép có thể kèm điều kiện. Phần lớn model trong bảng dưới thuộc loại này.
- **Mở hoàn toàn:** công bố cả trọng số, dữ liệu, code train, log và checkpoint trung gian, để người khác train lại được. OLMo của AI2 là ví dụ: model card OLMo 2 1B Instruct ghi "We are releasing all code, checkpoints, logs, and associated training details", README liệt kê hai bộ dữ liệu pretrain OLMo-mix-1124 và Dolmino-mix-1124 trên Hugging Face.
- **Giấy phép** quyết định bạn được làm gì: Apache 2.0 và MIT gần như không ràng buộc; giấy phép riêng (Llama, Qwen Research) thêm điều kiện về quy mô, cách đặt tên, hoặc cấm dùng thương mại.

Ba model 7B có thể chung kiến trúc Llama (Tuần 12, mục 8) nhưng khác hẳn nhau về giấy phép. Cùng một họ cũng có thể khác: trong Qwen2.5, bản 3B dùng giấy phép khác các bản 0,5B, 1,5B và 7B.

| Họ | Model nhỏ nên thử (tham số) | Giấy phép theo nguồn | Ghi chú | Nguồn đã mở |
| --- | --- | --- | --- | --- |
| Qwen2.5 (Alibaba) | 0.5B-Instruct (0,49B), 1.5B-Instruct (1,54B), 3B-Instruct (3,09B), 7B-Instruct (7,61B) | apache-2.0 cho 0,5B, 1,5B, 7B; **qwen-research** cho 3B | Có sẵn bản GGUF, AWQ, GPTQ chính chủ trong [collection Qwen2.5](https://huggingface.co/collections/Qwen/qwen25) | [0.5B](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct), [1.5B](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct), [3B](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct), [7B](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct) |
| Qwen3 | 0.6B, 1.7B, 4B, 8B (dense) và 30B-A3B, 235B-A22B (MoE) | "All our open-weight models are licensed under Apache 2.0" | Có bản Instruct-2507 và Thinking-2507 cho 4B | [README Qwen3 trên GitHub](https://github.com/QwenLM/Qwen3) |
| Llama 3.2 (Meta) | 1B (1,23B), 3B (3,21B) | Llama 3.2 Community License | Trên 700 triệu người dùng hoạt động mỗi tháng phải xin phép riêng; phân phối lại phải ghi "Built with Llama"; model train từ Llama phải có "Llama" ở đầu tên. Repo Hugging Face phải đăng nhập và chấp nhận điều khoản | [model card và LICENSE trong llama-models](https://github.com/meta-llama/llama-models/tree/main/models/llama3_2) |
| DeepSeek | R1-Distill-Qwen-1.5B, R1-Distill-Llama-8B | MIT cho code và trọng số; bản Qwen gốc từ Qwen2.5 (Apache 2.0), bản Llama-8B gốc từ Llama 3.1 (giấy phép Llama 3.1) | Fine-tune từ model khác bằng 800 nghìn mẫu do DeepSeek-R1 sinh | [README DeepSeek-R1](https://github.com/deepseek-ai/DeepSeek-R1) |
| Mistral | 7B Instruct v0.3, Nemo 12B | Codestral 22B (MNPL) và Mistral Large 2 (MRL) là giấy phép không thương mại; các bản khác cần kiểm trên trang model | 7B v0.3 thêm function calling so với v0.2 | [README mistral-inference](https://github.com/mistralai/mistral-inference) |
| Gemma (Google) | Gemma 4 E2B, E4B; Gemma 2 2B | Chưa mở được trang điều khoản khi viết bài: tự kiểm trên trang model trước khi dùng | README gọi là "open-weights"; template Gemma 2 không nhận vai system (mục 7) | [README gemma](https://github.com/google-deepmind/gemma) |
| OLMo 2 (AI2) | 0425-1B-Instruct (1B), 1124-7B-Instruct | Apache 2.0 | Mở cả dữ liệu, code, log, checkpoint; post-train bằng biến thể Tülu 3 SFT, rồi DPO, rồi RLVR | [model card 1B Instruct](https://huggingface.co/allenai/OLMo-2-0425-1B-Instruct), [README OLMo](https://github.com/allenai/OLMo) |

**Chọn cỡ cho máy học viên:** RTX 5060 8 GB và Mac M3 (bài giả định 16 GB như Tuần 12). Cỡ 0,5–8B là vùng an toàn: 0,5B và 1,5B chạy được ngay cả bf16; 8B chỉ chạy được trên RTX 5060 ở 4 bit (mục 4).

**Ví dụ số tính tay:** từ `config.json` thật của Qwen2.5-0.5B-Instruct (d = 896, 24 lớp, 14 head Q, 2 head KV, FFN 4864, vocab 151.936, `tie_word_embeddings: true`):

1. head\_dim = 896 / 14 = 64; K và V mỗi cái rộng 2 × 64 = 128.
2. Mỗi lớp: attention 2 × 896² + 2 × 896 × 128 + bias (896 + 128 + 128) = 1.836.160; SwiGLU 3 × 896 × 4864 = 13.074.432; 2 RMSNorm 1792. Cộng 14.912.384.
3. 24 lớp = 357.897.216; embedding 151.936 × 896 = 136.134.656 (dùng chung với lm\_head nên chỉ tính một lần); norm cuối 896. N = 494.032.768 ≈ 0,49B. Ở bf16: 494 triệu × 2 byte ≈ 988 MB.

**Code** (python thuần, chép số từ `config.json`):

```python
# s1_config.py — từ config.json thật của Qwen2.5-0.5B-Instruct, tính số tham số và dung lượng bf16
cfg = {"hidden_size": 896, "intermediate_size": 4864, "num_attention_heads": 14,
       "num_hidden_layers": 24, "num_key_value_heads": 2, "vocab_size": 151936,
       "tie_word_embeddings": True, "torch_dtype": "bfloat16"}          # chép từ config.json
d, h, L, V = cfg["hidden_size"], cfg["intermediate_size"], cfg["num_hidden_layers"], cfg["vocab_size"]
hd = d // cfg["num_attention_heads"]                 # head_dim = 64
kv = cfg["num_key_value_heads"] * hd                 # 128: chiều của K và V (GQA)
attn = d * d + d + 2 * (d * kv + kv) + d * d         # q (+bias), k, v (+bias), o — Qwen2 có bias ở q, k, v
mlp = 3 * d * h                                      # SwiGLU: gate, up, down
layer = attn + mlp + 2 * d                           # + 2 RMSNorm
emb = V * d
N = L * layer + d + emb * (1 if cfg["tie_word_embeddings"] else 2)
print(f"moi lop {layer:,} | embedding {emb:,} | N = {N:,}")
print(f"khong tinh embedding: {(N - emb) / 1e9:.2f} ty | ti le embedding {emb / N:.0%}")
print(f"bf16: {N * 2 / 1e6:.0f} MB (file model.safetensors tren HF ghi 988 MB)")
```

Kết quả thật:

```bash
moi lop 14,912,384 | embedding 136,134,656 | N = 494,032,768
khong tinh embedding: 0.36 ty | ti le embedding 28%
bf16: 988 MB (file model.safetensors tren HF ghi 988 MB)
```

Ba con số khớp nguồn: model card ghi 0,49B tổng và 0,36B không tính embedding; tab Files ghi `model.safetensors` 988 MB; `llama-bench` ở mục 6 in 494,03 M tham số. Ở model nhỏ, embedding chiếm tới 28% tham số vì vocab lớn (151.936) mà d nhỏ. Điều này sẽ làm lệch phép tính kích thước GGUF ở mục 4.

**Cách kiểm trên Hugging Face** (làm cho mọi model trước khi tải): đọc dòng `License` ở đầu model card; mở tab Files xem `config.json` (cỡ, số lớp, số head KV, `max_position_embeddings`) và dung lượng file trọng số; thấy nút yêu cầu chấp nhận điều khoản là repo bị khoá (gated), phải đăng nhập mới tải được.

**Liên hệ LLM:** phép đếm này là công thức mục 8 Tuần 12, giờ áp vào một model bạn sẽ thật sự chạy. Ở Lab 10 bạn sẽ fine-tune một model rồi có thể chia sẻ adapter: giấy phép của model gốc đi theo adapter đó, vì adapter vô dụng nếu không có trọng số gốc.

### 2. Base và Instruct: đọc model card để biết mình đang cầm gì

**Vì sao cần:** hầu hết họ model ra hai bản cùng cỡ, ví dụ `Qwen2.5-7B` và `Qwen2.5-7B-Instruct`. Tải nhầm bản base rồi hỏi "Thủ đô của Nhật là gì?", bạn có thể nhận về thêm ba câu hỏi nữa thay vì câu trả lời, và nghi model hỏng.

**Trực giác:** bản **base** chỉ được pretrain, giống GPT của Lab 5: đoán token kế tiếp của văn bản internet. Bản **Instruct** (hay "-it", "-Chat") là bản base được **post-train** thêm trên các cuộc hội thoại đã bọc chat template, nên biết rằng sau `<|im_start|>assistant` là một câu trả lời, rồi dừng bằng token kết thúc. Bản base dùng để fine-tune tiếp; bản Instruct dùng để chat, hoặc để fine-tune nhẹ cho một việc cụ thể.

| Đọc ở đâu trên model card | Qwen2.5-7B (base) | Qwen2.5-0.5B/7B-Instruct |
| --- | --- | --- |
| Tên repo | không có hậu tố | có `-Instruct` |
| Dòng "Training Stage" | "Pretraining" | "Pretraining & Post-training" |
| Lời dặn | "We do not recommend using base language models for conversations." | phần Quickstart dùng `apply_chat_template` |
| `generation_config.json` | (không mở trong bài) | sampling bật, temperature 0,7, top\_p 0,8, top\_k 20, repetition\_penalty 1,1; eos gồm 151645 (`<\|im_end\|>`) và 151643 |

Nguồn: [Qwen2.5-7B](https://huggingface.co/Qwen/Qwen2.5-7B), [Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct) và các file `config.json`, `generation_config.json`, `tokenizer_config.json` trong [tab Files](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/tree/main) (đã mở 21–22/10/2026).

Post-training là gì thì mỗi nhà ghi một kiểu. Model card Llama 3.2 ghi mỗi vòng gồm SFT, rejection sampling và DPO, lặp vài vòng. OLMo 2 1B Instruct đi theo thứ tự SFT (biến thể Tülu 3), rồi DPO, rồi RLVR. Bài giảng 2 tuần này dạy bước đầu tiên (SFT, kèm LoRA để làm nó trên máy 8 GB); **Tuần 14** dạy các bước sau (RLHF, Constitutional AI, DPO), tức phần biến một model "biết trả lời" thành "trả lời theo ý người dùng".

**Ví dụ tính tay:** vì sao bản base không dừng?

1. Bản Instruct được dạy rằng sau câu trả lời là token 151645 `<|im_end|>`, và công cụ chạy dừng khi gặp token này (nó nằm trong `eos_token_id`).
2. Bản base hiếm khi thấy `<|im_end|>` sau một câu trả lời trong dữ liệu pretrain, nên xác suất sinh ra nó rất thấp. Nó cứ viết tiếp cho đến `max_tokens`.
3. Trong API (mục 9), dấu hiệu là `finish_reason: "length"` (bị cắt vì đủ số token) thay vì `"stop"` (model tự dừng).

**Liên hệ LLM:** khi chọn model cho Lab 9, chọn bản Instruct. Khi chọn model gốc cho Lab 10, Bài giảng 2 dùng Qwen2.5-1.5B-Instruct làm điểm xuất phát; template dùng lúc fine-tune phải giống hệt template lúc chạy (mục 7). Các tham số sinh trong `generation_config.json` là gợi ý của nhà phát hành; Ollama và llama.cpp có mặc định riêng, nên khi so hai công cụ, hãy đặt cùng temperature.

### 3. safetensors: 8 byte độ dài, một header JSON, rồi đến dữ liệu thô

**Vì sao cần:** checkpoint của Lab 5 lưu bằng `torch.save`, tức dùng `pickle` của Python. Mở một file pickle tải từ người lạ có thể chạy code bất kỳ trên máy bạn. [README của safetensors](https://github.com/huggingface/safetensors) ghi lý do ra đời là "to remove the need to use `pickle` on `PyTorch`", và bảng so sánh ghi pickle "Unsafe, runs arbitrary code". Gần như mọi model trên Hugging Face giờ phát hành bằng `.safetensors`.

**Trực giác:** file chia ba phần: một con số cho biết header dài bao nhiêu, một "mục lục" JSON ghi tên, kiểu, shape và vị trí của từng tensor, rồi một khối byte liền mạch chứa số. Đọc file không chạy code nào, và muốn lấy một tensor thì chỉ cần nhảy tới đúng vị trí (README gọi là lazy loading).

Đặc tả trong mục Format của README (đã mở bản trên GitHub, commit `e246a25`, 22/9/2026):

- 8 byte đầu: N, số nguyên không dấu 64 bit little-endian, là độ dài header.
- N byte tiếp: chuỗi JSON UTF-8, phải bắt đầu bằng `{`, được đệm khoảng trắng ở cuối. Mỗi tensor là `{"dtype": "F16", "shape": [...], "data_offsets": [BEGIN, END]}`; offset tính từ đầu vùng dữ liệu, không phải từ đầu file. Khoá đặc biệt `__metadata__` chỉ chứa cặp chuỗi–chuỗi.
- Phần còn lại: dữ liệu, little-endian, thứ tự hàng trước (C order), không được có lỗ hổng.

**Ví dụ số tính tay:** lưu hai tensor, embedding 10 × 4 ở F16 và một vector norm dài 4 ở F32.

1. Embedding: 40 số × 2 byte = 80 byte, nằm ở `[0, 80]`. Norm: 4 × 4 = 16 byte, nằm ở `[80, 96]`. Vùng dữ liệu 96 byte.
2. Header JSON (kể cả `__metadata__`) dài 208 byte sau khi đệm cho chia hết 8. 208 = 0xD0, nên 8 byte đầu là `d0 00 00 00 00 00 00 00` (little-endian: byte thấp trước), byte thứ 9 là `7b` = `{`.
3. File = 8 + 208 + 96 = 312 byte. Muốn đọc norm: nhảy tới byte 8 + 208 + 80 = 296 và đọc 16 byte.

**Code** (python thuần + numpy, viết theo đặc tả trên, không dùng thư viện safetensors):

```python
# s3_safetensors.py — tự viết rồi tự đọc một file .safetensors, chỉ dùng thư viện chuẩn + numpy
import json, struct
import numpy as np

def save_safetensors(path, tensors, metadata=None):
    header, offset, blobs = {}, 0, []
    for name, arr in tensors.items():
        arr = np.ascontiguousarray(arr)                      # hàng-trước (C order)
        dtype = {np.float32: "F32", np.float16: "F16", np.int64: "I64"}[arr.dtype.type]
        raw = arr.astype(arr.dtype.newbyteorder("<")).tobytes()   # little-endian
        header[name] = {"dtype": dtype, "shape": list(arr.shape),
                        "data_offsets": [offset, offset + len(raw)]}
        blobs.append(raw); offset += len(raw)
    if metadata:
        header["__metadata__"] = metadata                    # chỉ được chứa chuỗi
    hjson = json.dumps(header, separators=(",", ":")).encode("utf-8")
    hjson += b" " * (-len(hjson) % 8)                       # đệm khoảng trắng cho chẵn 8 byte
    with open(path, "wb") as f:
        f.write(struct.pack("<Q", len(hjson)))               # 8 byte: độ dài header, u64 little-endian
        f.write(hjson)
        for b in blobs:
            f.write(b)

def read_header(path):
    with open(path, "rb") as f:
        n = struct.unpack("<Q", f.read(8))[0]
        return n, json.loads(f.read(n))

def load_tensor(path, name):
    n, header = read_header(path)
    info = header[name]
    begin, end = info["data_offsets"]
    with open(path, "rb") as f:
        f.seek(8 + n + begin)                                # offset tính từ đầu vùng dữ liệu
        raw = f.read(end - begin)
    dt = {"F32": "<f4", "F16": "<f2", "I64": "<i8"}[info["dtype"]]
    return np.frombuffer(raw, dtype=dt).reshape(info["shape"])

rng = np.random.default_rng(0)
tensors = {
    "model.embed_tokens.weight": rng.standard_normal((10, 4)).astype(np.float16),
    "model.layers.0.input_layernorm.weight": np.ones(4, dtype=np.float32),
}
save_safetensors("tiny.safetensors", tensors, metadata={"format": "pt"})

with open("tiny.safetensors", "rb") as f:
    head = f.read(16)
print("16 byte dau (hex):", head.hex(" "))
n, header = read_header("tiny.safetensors")
print("do dai header N =", n)
for k, v in header.items():
    print(f"  {k}: {v}")
import os
print("kich thuoc file:", os.path.getsize("tiny.safetensors"), "= 8 +", n, "+",
      sum(v["data_offsets"][1] - v["data_offsets"][0] for k, v in header.items() if k != "__metadata__"))
w = load_tensor("tiny.safetensors", "model.embed_tokens.weight")
print("doc lai embed_tokens trung ban goc:", np.array_equal(w, tensors["model.embed_tokens.weight"]), w.dtype, w.shape)
```

Kết quả thật:

```bash
16 byte dau (hex): d0 00 00 00 00 00 00 00 7b 22 6d 6f 64 65 6c 2e
do dai header N = 208
  model.embed_tokens.weight: {'dtype': 'F16', 'shape': [10, 4], 'data_offsets': [0, 80]}
  model.layers.0.input_layernorm.weight: {'dtype': 'F32', 'shape': [4], 'data_offsets': [80, 96]}
  __metadata__: {'format': 'pt'}
kich thuoc file: 312 = 8 + 208 + 96
doc lai embed_tokens trung ban goc: True float16 (10, 4)
```

`7b 22 6d 6f 64 65 6c 2e` là `{"model.`: header đọc được bằng mắt. Code chỉ xử lý F16, F32, I64 vì numpy không có kiểu bf16; bảng so sánh trong README cũng ghi npz "No `bfloat16` support". File thật của Qwen lưu bf16 (config ghi torch\_dtype là bfloat16, file nặng 2 byte mỗi tham số), ứng với `"dtype": "BF16"`; muốn đọc bằng numpy phải đọc 2 byte thành `uint16`, dịch trái 16 bit rồi xem như float32 (bf16 là nửa trên của float32, Tuần 11).

**Liên hệ LLM:** model lớn hơn khoảng vài GB thường chia thành nhiều file `model-00001-of-0000k.safetensors` kèm `model.safetensors.index.json` ghi tensor nào nằm file nào. Tên tensor trong header (`model.layers.0.self_attn.q_proj.weight`, ...) là tên mà LoRA dùng để chọn target modules ở Bài giảng 2, và adapter LoRA sau khi train cũng lưu thành một file `.safetensors` nhỏ.

### 4. GGUF: một file chứa cả trọng số lượng tử hoá, tokenizer và chat template

**Vì sao cần:** llama.cpp và Ollama đọc GGUF, không đọc safetensors. Trang GGUF của một model thường có cả chục file, ví dụ tám bản Q2\_K, Q3\_K\_M, Q4\_0, Q4\_K\_M, Q5\_0, Q5\_K\_M, Q6\_K, Q8\_0 (đúng danh sách của [Qwen2.5-1.5B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF)). Bạn cần biết trước file nào nặng bao nhiêu và đánh đổi gì.

**Trực giác:** safetensors chỉ là một túi tensor; cấu hình nằm ở `config.json`, tokenizer ở `tokenizer.json`, template ở `tokenizer_config.json`. GGUF gói tất cả vào một file. [Trang GGUF của Hugging Face](https://huggingface.co/docs/hub/gguf) nói GGUF "encodes both the tensors and a standardized set of metadata". Cấu trúc (theo `gguf_reader.py` và `constants.py` trong thư mục `gguf-py` của llama.cpp):

1. Header: 4 byte magic `GGUF`, version (u32, hiện là 3), số tensor (u64), số cặp key–value (u64).
2. Metadata key–value có kiểu: `general.architecture`, `qwen2.block_count`, `tokenizer.ggml.tokens`, `tokenizer.chat_template`, ...
3. Bảng tensor: tên, shape, kiểu (F16, Q8\_0, Q4\_K, ...), offset.
4. Dữ liệu tensor, căn lề theo `GGUF_DEFAULT_ALIGNMENT = 32` byte.

Mỗi kiểu lượng tử là absmax/zero-point theo nhóm của Tuần 12 với một cách đóng gói cụ thể. Số bit thật lấy từ bảng `GGML_QUANT_SIZES` (số trọng số mỗi block, số byte mỗi block) trong `gguf-py/gguf/constants.py`:

| Kiểu | Block | Byte/block | Bit/trọng số | Cách lưu (trang GGUF của HF) |
| --- | --- | --- | --- | --- |
| F16 | 1 | 2 | 16 | số thực 16 bit |
| Q8\_0 | 32 | 34 | 8,5 | w = q × block\_scale; 32 số int8 + 1 scale fp16 |
| Q6\_K | 256 | 210 | 6,5625 | super-block 16 block × 16 trọng số, scale 8 bit |
| Q5\_K | 256 | 176 | 5,5 | super-block 8 × 32, w = q × scale + min |
| Q4\_K | 256 | 144 | 4,5 | super-block 8 × 32, w = q × scale(6 bit) + min(6 bit) |
| Q4\_0 | 32 | 18 | 4,5 | w = q × block\_scale; trang HF ghi là kiểu cũ "legacy" |

**Q4\_K\_M không phải một kiểu mà là một công thức trộn.** Trong `src/llama-quant.cpp`, Q4\_K\_M để đa số tensor ở Q4\_K, nâng `attn_q/k/v` gộp (nếu có) lên Q5\_K, và nâng `attn_v`, `ffn_down` lên Q6\_K ở các lớp mà hàm `use_more_bits` chọn (1/8 số lớp đầu, 1/8 cuối, và cứ 3 lớp một ở giữa). Vì vậy số bit trung bình lớn hơn 4,5. [README của llama-quantize](https://github.com/ggml-org/llama.cpp/tree/master/tools/quantize) đo trên Llama-3.1-8B: Q4\_K\_M 4,8944 bit/trọng số (4,58 GiB), Q8\_0 8,5008 (7,95 GiB), F16 16,0005 (14,96 GiB).

**Ví dụ số tính tay:** kích thước = N × bit / 8.

1. Llama-3.1-8B, Q8\_0: 8,03 × 10⁹ × 8,5 / 8 = 8,53 GB = 7,95 GiB. Khớp README.
2. Qwen2.5-1.5B, Q8\_0: 1,54 × 10⁹ × 8,5 / 8 = 1,64 GB. Nhưng trang GGUF ghi 1,89 GB, dư 0,25 GB.
3. 0,25 GB gần đúng một ma trận 151.936 × 1536 ở Q8\_0: 233 triệu × 8,5 / 8 ≈ 0,25 GB. Con số khớp nếu file lưu lm\_head thành một tensor riêng thay vì dùng chung embedding. Bài chưa mở file để kiểm; bạn kiểm được bằng `GGUFReader` ở code dưới, xem có tensor `output.weight` hay không.

**Công thức** (nếu mỗi block g số chiếm B byte; với file trộn thì cộng từng tensor):

```latex
b_w = \frac{8B}{g}, \qquad \text{kích thước file} \approx \sum_{\text{tensor } i} \frac{N_i \, b_{w,i}}{8} + \text{metadata}
```

**Code 1** (ghi một GGUF nhỏ bằng `gguf-py` của llama.cpp, tự đọc header bằng `struct`, rồi đo sai số lượng tử):

```python
# s4_gguf.py — ghi một file GGUF nhỏ bằng gguf-py (thư viện Python đi kèm llama.cpp), rồi tự đọc header bằng struct
# chạy: PYTHONPATH=llama.cpp/gguf-py python s4_gguf.py   (hoặc pip install gguf)
import struct
import numpy as np
from gguf import GGUFWriter, GGUFReader, GGMLQuantizationType as T, GGML_QUANT_SIZES
from gguf.quants import quantize, dequantize

rng = np.random.default_rng(0)
w = rng.normal(0, 0.02, (64, 256)).astype(np.float32)          # 16.384 trọng số

wr = GGUFWriter("tiny.gguf", "llama")
wr.add_name("tiny-demo")
wr.add_context_length(256)
wr.add_embedding_length(256)
wr.add_block_count(1)
wr.add_tensor("blk.0.ffn_up.weight", quantize(w, T.Q8_0), raw_dtype=T.Q8_0)
wr.add_tensor("blk.0.ffn_gate.weight", quantize(w, T.Q4_0), raw_dtype=T.Q4_0)
wr.add_tensor("output_norm.weight", np.ones(256, dtype=np.float32))
wr.write_header_to_file(); wr.write_kv_data_to_file(); wr.write_tensors_to_file(); wr.close()

# (a) tự đọc 24 byte đầu theo đặc tả: magic "GGUF", version u32, số tensor u64, số cặp key-value u64
with open("tiny.gguf", "rb") as f:
    magic, ver, n_tensor, n_kv = struct.unpack("<4sIQQ", f.read(24))
print("magic:", magic, "| version:", ver, "| so tensor:", n_tensor, "| so key-value:", n_kv)

# (b) đọc lại bằng GGUFReader: metadata và bảng tensor
r = GGUFReader("tiny.gguf")
for k, field in r.fields.items():
    if k.startswith("general.") or k.startswith("llama."):
        print(f"  kv  {k} = {field.contents()}")
for t in r.tensors:
    blk, tsz = GGML_QUANT_SIZES[t.tensor_type]
    print(f"  tensor {t.name:22s} {t.tensor_type.name:5s} shape {[int(s) for s in t.shape]} "
          f"{t.n_bytes:6d} byte = {8 * t.n_bytes / t.n_elements:.4f} bit/trong so (block {blk}, {tsz} byte)")

# (c) giải lượng tử để đo sai số, như s7_quant.py của tuần 12
for t in r.tensors[:2]:
    wq = dequantize(t.data, t.tensor_type).reshape(w.shape)
    print(f"  {t.tensor_type.name}: sai so tuong doi {np.linalg.norm(wq - w) / np.linalg.norm(w):.2%}")
```

Kết quả thật:

```bash
magic: b'GGUF' | version: 3 | so tensor: 3 | so key-value: 5
  kv  general.architecture = llama
  kv  general.name = tiny-demo
  kv  llama.context_length = 256
  kv  llama.embedding_length = 256
  kv  llama.block_count = 1
  tensor blk.0.ffn_up.weight    Q8_0  shape [256, 64]  17408 byte = 8.5000 bit/trong so (block 32, 34 byte)
  tensor blk.0.ffn_gate.weight  Q4_0  shape [256, 64]   9216 byte = 4.5000 bit/trong so (block 32, 18 byte)
  tensor output_norm.weight     F32   shape [256]   1024 byte = 32.0000 bit/trong so (block 1, 4 byte)
  Q8_0: sai so tuong doi 0.53%
  Q4_0: sai so tuong doi 8.60%
```

Hai điểm cần nhớ. Shape trong GGUF in ngược với numpy: ma trận numpy (64, 256) hiện là `[256, 64]`, vì GGUF ghi chiều chạy nhanh nhất trước. `gguf-py` chưa viết hàm `quantize` cho Q4\_K (gọi thì báo `NotImplementedError`), nên code dùng Q4\_0; Q4\_K thật do chương trình C++ `llama-quantize` làm (mục 6). Sai số 8,6% của Q4\_0 khớp với mức 8–10% của int4 theo nhóm 32 ở Tuần 12.

**Code 2** (kích thước file cho bốn cỡ model):

```python
# s4_size.py — kích thước file GGUF = số tham số × bit/trọng số / 8. Bit/trọng số lấy từ nguồn llama.cpp.
GiB = 2**30
# (block, byte mỗi block) trong gguf-py/gguf/constants.py (GGML_QUANT_SIZES)
for name, blk, nbytes in [("F16", 1, 2), ("Q8_0", 32, 34), ("Q6_K", 256, 210), ("Q5_K", 256, 176),
                          ("Q4_K", 256, 144), ("Q4_0", 32, 18)]:
    print(f"{name:5s}: {nbytes:3d} byte / {blk:3d} trong so = {8 * nbytes / blk:.4f} bit/trong so")

# Q4_K_M là HỖN HỢP (một số tensor lên Q6_K): llama.cpp đo trên Llama-3.1-8B được 4,8944 bit/trọng số
models = {"Qwen2.5-0.5B": 0.494e9, "Qwen2.5-1.5B": 1.54e9, "Qwen2.5-3B": 3.09e9, "Llama-3.1-8B": 8.03e9}
print(f"\n{'model':13s} {'F16':>9s} {'Q8_0':>9s} {'Q4_K_M~':>9s}   (GiB; Q4_K_M~ dung 4.8944 bit)")
for m, N in models.items():
    print(f"{m:13s} " + " ".join(f"{N * b / 8 / GiB:9.2f}" for b in (16, 8.5, 4.8944)))
```

Kết quả thật:

```bash
F16  :   2 byte /   1 trong so = 16.0000 bit/trong so
Q8_0 :  34 byte /  32 trong so = 8.5000 bit/trong so
Q6_K : 210 byte / 256 trong so = 6.5625 bit/trong so
Q5_K : 176 byte / 256 trong so = 5.5000 bit/trong so
Q4_K : 144 byte / 256 trong so = 4.5000 bit/trong so
Q4_0 :  18 byte /  32 trong so = 4.5000 bit/trong so

model               F16      Q8_0   Q4_K_M~   (GiB; Q4_K_M~ dung 4.8944 bit)
Qwen2.5-0.5B       0.92      0.49      0.28
Qwen2.5-1.5B       2.87      1.52      0.88
Qwen2.5-3B         5.76      3.06      1.76
Llama-3.1-8B      14.96      7.95      4.58
```

So với số thật:

| Model | Ước Q8\_0 / Q4\_K\_M (GiB) | Thật Q8\_0 / Q4\_K\_M (GiB) | Nguồn số thật |
| --- | --- | --- | --- |
| Llama-3.1-8B | 7,95 / 4,58 | 7,95 / 4,58 | README llama-quantize |
| Qwen2.5-1.5B | 1,52 / 0,88 | 1,76 / 1,04 (trang ghi 1,89 GB / 1,12 GB) | [Qwen2.5-1.5B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) |
| Qwen2.5-0.5B (cùng hình dạng) | 0,49 / 0,28 | 0,49 / 0,36 (500,79 MiB / 373,71 MiB) | tự chạy `llama-quantize` ở mục 6 |

Với 8B, ước lượng khớp tới hai chữ số vì bit/trọng số đo ngay trên model đó. Model nhỏ lệch nhiều hơn vì hai lý do thật. Khi lượng tử bản 0,5B, `llama-quantize` in ra: "ncols 896 not divisible by 256 (required for type q4\_K) -> falling back to q5\_0" cho 144/290 tensor, nên Q4\_K\_M của 0,5B thật ra là 6,35 bit/trọng số. Ngoài ra, embedding (28% tham số, mục 1) bị đưa lên Q8\_0. Quy tắc thực hành: với model dưới 3B, đọc dung lượng trên trang Files, đừng chỉ nhân.

**Liên hệ LLM:** mặc định của llama.cpp khi tải bằng `-hf` là Q4\_K\_M (theo `llama-bench --help`: "default to Q4\_K\_M"). Bảng đo của llama.cpp cho Llama-3-8B cũng cho thấy đánh đổi: so với F16, perplexity tăng 0,0026 ở Q8\_0 và 0,1754 ở Q4\_K\_M (ghi trong `quantize.cpp`). Lab 9 chạy Q4\_K\_M và gợi ý đo thêm Q8\_0 nếu còn thời gian, để bạn tự thấy đổi kích thước lấy tốc độ.

### 5. MLX trên Apple Silicon: unified memory, mlx\_lm.generate, model từ mlx-community

**Vì sao cần:** trên Mac, llama.cpp và Ollama chạy được (qua Metal), nhưng MLX là thư viện của chính Apple, và gói `mlx-lm` vừa sinh văn bản vừa fine-tune được. Lab 10 dùng `mlx_lm.lora` trên Mac, nên Lab 9 làm quen với `mlx_lm.generate` trước.

**Trực giác:** trên PC, model phải nằm trong 8 GB VRAM riêng của RTX 5060; RAM máy không giúp GPU đọc nhanh hơn. Trên M3, CPU và GPU dùng chung một bộ nhớ (unified memory, Tuần 12 mục 4): máy 16 GB cho GPU đọc được model lớn hơn 8 GB, nhưng chỉ với 100 GB/s, và phần đó tranh chỗ với trình duyệt và hệ điều hành. Một "model MLX" là một thư mục `model*.safetensors` + `config.json`; nếu đã lượng tử, `config.json` có thêm khoá `"quantization"` ghi `group_size` và `bits` (đọc trong `mlx_lm/utils.py`). Tức MLX dùng lại định dạng safetensors của mục 3, không dùng GGUF.

Lượng tử mặc định của `mlx_lm` là kiểu `affine` với nhóm 64 và 4 bit (hàm `defaults_for_mode` trong `mlx_lm/utils.py`), mỗi nhóm lưu scale và bias, đúng kiểu zero-point theo nhóm của Tuần 12.

**Ví dụ số tính tay:** Qwen2.5-1.5B (1,54B tham số) ở MLX 4 bit nhóm 64.

1. Bit/trọng số = 4 + (16 + 16) / 64 = 4,5 (scale và bias, mỗi cái 16 bit, chia cho 64 trọng số).
2. Kích thước ≈ 1,54 × 10⁹ × 4,5 / 8 = 0,87 GB = 0,81 GiB.
3. Trần decode trên M3: 100 / 0,87 ≈ 115 token/giây. Nhóm 32 thay vì 64 cho 5 bit/trọng số: chính xác hơn, nặng hơn 11%.

**Công thức:**

```latex
b_w^{\text{MLX}} = b + \frac{2 \times 16}{g} \qquad (b = 4,\ g = 64 \Rightarrow 4{,}5)
```

**Code** (python thuần, chạy được mọi nơi):

```python
# s5_mlx_size.py — MLX lượng tử hoá "affine": mỗi nhóm g trọng số lưu thêm scale và bias (16 bit mỗi cái)
# mặc định của mlx_lm (mlx_lm/utils.py, defaults_for_mode): affine -> group_size 64, bits 4
GiB = 2**30
def bpw(bits, g, meta_bits=16):
    return bits + 2 * meta_bits / g                  # scale + bias
for bits, g in [(4, 64), (4, 32), (8, 64)]:
    print(f"{bits} bit, nhom {g:2d}: {bpw(bits, g):.3f} bit/trong so")

models = {"Qwen2.5-0.5B": 0.494e9, "Qwen2.5-1.5B": 1.54e9, "Qwen2.5-3B": 3.09e9, "Llama-3.1-8B": 8.03e9}
print(f"\n{'model':13s} {'bf16':>6s} {'8bit':>6s} {'4bit':>6s}  GiB | tran decode M3 100 GB/s (tok/s)")
for m, N in models.items():
    sz = [N * b / 8 for b in (16, bpw(8, 64), bpw(4, 64))]
    print(f"{m:13s} " + " ".join(f"{s / GiB:6.2f}" for s in sz) + " | " +
          " ".join(f"{100e9 / s:6.1f}" for s in sz))
```

Kết quả thật:

```bash
4 bit, nhom 64: 4.500 bit/trong so
4 bit, nhom 32: 5.000 bit/trong so
8 bit, nhom 64: 8.500 bit/trong so

model           bf16   8bit   4bit  GiB | tran decode M3 100 GB/s (tok/s)
Qwen2.5-0.5B    0.92   0.49   0.26 |  101.2  190.5  359.9
Qwen2.5-1.5B    2.87   1.52   0.81 |   32.5   61.1  115.4
Qwen2.5-3B      5.76   3.06   1.62 |   16.2   30.5   57.5
Llama-3.1-8B   14.96   7.95   4.21 |    6.2   11.7   22.1
```

Cột 4 bit giả định mọi tensor đều 4 bit; con số thật lệch với model nhỏ vì cùng lý do ở mục 4. Các dòng 0,5B và 1,5B có trần rất cao, nhưng ở cỡ này chi phí gọi kernel và Python chiếm phần lớn thời gian (Tuần 12 mục 4, dòng GPT Lab 5).

**Lệnh chạy trên Mac** (lấy từ [README mlx-lm](https://github.com/ml-explore/mlx-lm), commit `72be8c9`, 20/10/2026; sandbox không có Mac nên bài chưa chạy, bạn chạy trong Lab 9):

```bash
pip install mlx-lm
mlx_lm.generate --prompt "How tall is Mt Everest?"          # model mặc định: mlx-community/Llama-3.2-3B-Instruct-4bit
mlx_lm.generate --model mlx-community/Mistral-7B-Instruct-v0.3-4bit --prompt "Thủ đô của Nhật là gì?"
mlx_lm.convert --model Qwen/Qwen2.5-1.5B-Instruct -q      # tự lượng tử từ repo safetensors gốc, ra thư mục mlx_model
mlx_lm.server --model mlx-community/Mistral-7B-Instruct-v0.3-4bit   # API kiểu OpenAI ở localhost:8080 (mục 9)
```

Python (đúng ví dụ trong README; chú ý `apply_chat_template`, mục 7):

```python
from mlx_lm import load, generate

model, tokenizer = load("mlx-community/Mistral-7B-Instruct-v0.3-4bit")
messages = [{"role": "user", "content": "Write a story about Einstein"}]
prompt = tokenizer.apply_chat_template(messages, add_generation_prompt=True)
text = generate(model, tokenizer, prompt=prompt, verbose=True)
```

README còn ghi: model lớn so với RAM có thể chậm; `mlx-lm` cố "wire" (ghim) vùng nhớ của model và cache, việc này cần macOS 15 trở lên; nếu thấy cảnh báo "\[WARNING\] Generating with a model that requires ..." thì có thể tăng giới hạn bằng `sudo sysctl iogpu.wired_limit_mb=N`, với N lớn hơn cỡ model (MB) và nhỏ hơn RAM máy. `mlx_lm.server` có cờ `--kv-bits 4` để lượng tử cả KV cache.

**Liên hệ LLM:** tổ chức [mlx-community](https://huggingface.co/mlx-community) trên Hugging Face có sẵn rất nhiều model đã chuyển (README ghi "Thousands"), tên thường có đuôi `-4bit` hay `-8bit`. Model chuyển sẵn vẫn mang giấy phép của model gốc (mục 1). Khi không tìm thấy bản chuyển sẵn, `mlx_lm.convert -q` tự làm từ repo safetensors gốc.

### 6. llama.cpp và Ollama: lượng tử, đo bằng llama-bench, chạy server

**Vì sao cần:** Tuần 12 mục 10 giới thiệu ba công cụ. Bây giờ bạn cần ba thao tác cụ thể cho Lab 9: tạo (hoặc tải) đúng file GGUF, đo token/giây bằng một công cụ chuẩn thay vì bấm giờ tay, và bật một server để code Python gọi vào.

**Trực giác:** llama.cpp là bộ chương trình C/C++ (`llama-quantize`, `llama-bench`, `llama-server`, `llama-cli`). Ollama bọc một engine như vậy (README Ollama liệt kê llama.cpp là một backend) kèm kho model, lệnh `ollama run` và một "công thức" gọi là Modelfile. Dùng Ollama khi cần nhanh gọn; dùng llama.cpp khi cần đo và chỉnh từng cờ.

**Làm thật trong sandbox.** Build llama.cpp bản CPU (commit `0a1ef30`):

```bash
git clone https://github.com/ggml-org/llama.cpp && cd llama.cpp
cmake -B build -DCMAKE_BUILD_TYPE=Release -DLLAMA_CURL=OFF
cmake --build build -j2 --target llama-bench llama-server llama-quantize
```

Trên RTX 5060 cần thêm `-DGGML_CUDA=ON` khi `cmake`; trên Mac, Metal được bật sẵn. Hoặc tải bản build sẵn theo README llama.cpp.

Vì sandbox không tải được model, script dưới đây tạo một GGUF F16 cùng hình dạng Qwen2.5-0.5B (mục 1), trọng số ngẫu nhiên, tokenizer lấy từ `models/ggml-vocab-qwen2.gguf` và template lấy từ `models/templates/Qwen-Qwen2.5-7B-Instruct.jinja`, cả hai có sẵn trong repo llama.cpp. Tốc độ chỉ phụ thuộc hình dạng và kiểu số, không phụ thuộc giá trị trọng số, nên số đo dùng được. Bạn có model thật thì bỏ bước này.

```python
# make_fake_qwen.py — GGUF F16 cùng HÌNH DẠNG với Qwen2.5-0.5B-Instruct (config.json thật), trọng số ngẫu nhiên
# chạy: PYTHONPATH=llama.cpp/gguf-py python make_fake_qwen.py llama.cpp fake-0.5b-f16.gguf
import sys, numpy as np
from gguf import GGUFWriter, GGUFReader
LC = sys.argv[1]; out = sys.argv[2]
d, L, nq, nkv, hd, ffn, V = 896, 24, 14, 2, 64, 4864, 151936
voc = GGUFReader(f"{LC}/models/ggml-vocab-qwen2.gguf")
tmpl = open(f"{LC}/models/templates/Qwen-Qwen2.5-7B-Instruct.jinja").read()
w = GGUFWriter(out, "qwen2")
w.add_name("fake-qwen2.5-0.5b-shape"); w.add_block_count(L); w.add_context_length(32768)
w.add_embedding_length(d); w.add_feed_forward_length(ffn); w.add_head_count(nq); w.add_head_count_kv(nkv)
w.add_rope_freq_base(1e6); w.add_layer_norm_rms_eps(1e-6); w.add_file_type(1)
w.add_tokenizer_model("gpt2"); w.add_tokenizer_pre("qwen2")
w.add_token_list(voc.fields["tokenizer.ggml.tokens"].contents())
w.add_token_types(voc.fields["tokenizer.ggml.token_type"].contents())
w.add_token_merges(voc.fields["tokenizer.ggml.merges"].contents())
w.add_eos_token_id(151645); w.add_pad_token_id(151643); w.add_bos_token_id(151643); w.add_add_bos_token(False)
w.add_chat_template(tmpl)
rng = np.random.default_rng(0)
R = lambda *s: (rng.standard_normal(s, dtype=np.float32) * 0.02).astype(np.float16)
w.add_tensor("token_embd.weight", R(V, d))                       # dùng chung với lm_head (tied)
for i in range(L):
    p = f"blk.{i}."
    w.add_tensor(p + "attn_norm.weight", np.ones(d, np.float32))
    w.add_tensor(p + "attn_q.weight", R(nq * hd, d)); w.add_tensor(p + "attn_q.bias", np.zeros(nq * hd, np.float32))
    w.add_tensor(p + "attn_k.weight", R(nkv * hd, d)); w.add_tensor(p + "attn_k.bias", np.zeros(nkv * hd, np.float32))
    w.add_tensor(p + "attn_v.weight", R(nkv * hd, d)); w.add_tensor(p + "attn_v.bias", np.zeros(nkv * hd, np.float32))
    w.add_tensor(p + "attn_output.weight", R(d, nq * hd))
    w.add_tensor(p + "ffn_norm.weight", np.ones(d, np.float32))
    w.add_tensor(p + "ffn_gate.weight", R(ffn, d)); w.add_tensor(p + "ffn_up.weight", R(ffn, d))
    w.add_tensor(p + "ffn_down.weight", R(d, ffn))
w.add_tensor("output_norm.weight", np.ones(d, np.float32))
w.write_header_to_file(); w.write_kv_data_to_file(); w.write_tensors_to_file(); w.close()
print("ok")
```

File ra nặng 994.156.064 byte. Lượng tử bằng `llama-quantize <vào> <ra> <kiểu> <số luồng>`:

```bash
llama-quantize fake-0.5b-f16.gguf fake-0.5b-Q8_0.gguf Q8_0 2
llama-quantize fake-0.5b-f16.gguf fake-0.5b-Q4_K_M.gguf Q4_K_M 2
```

Kết quả thật (các dòng tóm tắt trong log):

```bash
llama_model_quantize_impl: model size  =   942.43 MiB (16.00 BPW)
llama_model_quantize_impl: quant size  =   500.79 MiB (8.50 BPW)
---
llama_model_quantize_impl: model size  =   942.43 MiB (16.00 BPW)
llama_model_quantize_impl: quant size  =   373.71 MiB (6.35 BPW)
llama_model_quantize_impl: WARNING: 144 of 290 tensor(s) required fallback quantization
```

Đo bằng `llama-bench`: nó chạy riêng hai bài, `pp` (prompt processing, tức prefill N token prompt) và `tg` (text generation, tức decode N token), mỗi bài lặp `-r` lần và in trung bình ± độ lệch. Mặc định là `-p 512 -n 128 -r 5`; sandbox dùng số nhỏ hơn cho nhanh:

```bash
llama-bench -m fake-0.5b-f16.gguf -m fake-0.5b-Q8_0.gguf -m fake-0.5b-Q4_K_M.gguf -p 128 -n 32 -r 2 -t 2
```

Kết quả thật:

```bash
| model                          |       size |     params | backend    | threads |            test |                  t/s |
| ------------------------------ | ---------: | ---------: | ---------- | ------: | --------------: | -------------------: |
| qwen2 1B F16                   | 942.43 MiB |   494.03 M | CPU        |       2 |           pp128 |       189.06 ± 12.66 |
| qwen2 1B F16                   | 942.43 MiB |   494.03 M | CPU        |       2 |            tg32 |         13.98 ± 2.17 |
| qwen2 1B Q8_0                  | 500.79 MiB |   494.03 M | CPU        |       2 |           pp128 |        177.65 ± 9.40 |
| qwen2 1B Q8_0                  | 500.79 MiB |   494.03 M | CPU        |       2 |            tg32 |         20.37 ± 0.44 |
| qwen2 1B Q4_K - Medium         | 373.71 MiB |   494.03 M | CPU        |       2 |           pp128 |       172.61 ± 12.25 |
| qwen2 1B Q4_K - Medium         | 373.71 MiB |   494.03 M | CPU        |       2 |            tg32 |         21.48 ± 0.70 |
```

Cách đọc: cột `tg` tăng khi file nhỏ đi (14,0 → 20,4 → 21,5), đúng dự đoán "decode bị giới hạn bởi băng thông". Cột `pp` gần như không đổi, thậm chí F16 nhanh nhất: prefill bị giới hạn bởi phép tính, và trọng số lượng tử còn phải giải nén trước khi nhân. Prefill nhanh hơn decode khoảng 8–13 lần. Mục 8 so các số này với trần.

Bật server API kiểu OpenAI:

```bash
llama-server -m fake-0.5b-Q4_K_M.gguf -c 2048 -t 2 --port 8080
curl -s localhost:8080/health
```

Kết quả thật:

```bash
llama_server: listening on http://127.0.0.1:8080
{"status":"ok"}
```

`--jinja` (dùng chat template Jinja trong file GGUF) đã bật mặc định trong bản này, theo `llama-server --help`. Mục 7 và 9 gọi vào server này.

**Lệnh cho máy học viên** (chưa chạy trong sandbox vì cần tải model):

```bash
# llama.cpp: tải thẳng từ Hugging Face (lệnh in trên trang Qwen2.5-1.5B-Instruct-GGUF)
llama-server -hf Qwen/Qwen2.5-1.5B-Instruct-GGUF:Q4_K_M
llama-bench  -hf Qwen/Qwen2.5-1.5B-Instruct-GGUF:Q4_K_M          # mặc định pp512, tg128, 5 lần
# RTX 5060: thêm -ngl 99 để đưa mọi lớp lên GPU (cờ có trong ví dụ của README Qwen3)

# Ollama: cùng file GGUF, lệnh in trên trang model
ollama run hf.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF:Q4_K_M
```

Modelfile của Ollama (cú pháp theo `docs/modelfile.mdx` của Ollama) dùng khi bạn đã có file GGUF riêng, ví dụ sau khi fine-tune ở Lab 10:

```bash
# Modelfile
FROM ./qwen2.5-1.5b-instruct-q4_k_m.gguf
PARAMETER temperature 0.7
PARAMETER num_ctx 4096
SYSTEM Trả lời ngắn gọn bằng tiếng Việt.
```

```bash
ollama create qwen-vi -f Modelfile
ollama run qwen-vi
ollama show --modelfile qwen-vi      # xem lại Modelfile, kể cả TEMPLATE Ollama đang dùng
```

Chú ý: `TEMPLATE` trong Modelfile viết bằng cú pháp riêng của Ollama (`{{ .System }}`, `{{ .Prompt }}`, `{{ .Response }}`), không phải Jinja. Nếu bạn tự viết `TEMPLATE` sai, model trả lời kém mà không báo lỗi (mục 7).

**Liên hệ LLM:** `llama-bench` cho bạn hai con số tách bạch, đúng hai pha của Tuần 12 mục 1. Trong Lab 9, ghi cả `pp512` và `tg128` cho mỗi cặp model × định dạng × máy; đừng lấy một con số "token/giây" chung chung từ giao diện chat.

### 7. Chat template: chuỗi thật sự đi vào model

**Vì sao cần:** model không nhận "danh sách tin nhắn", nó chỉ nhận một dãy token. Ai đó phải biến `[{"role": "user", "content": ...}]` thành một chuỗi theo đúng khuôn mà model đã thấy lúc post-train. Sai khuôn thì model vẫn chạy, không báo lỗi, chỉ trả lời kém đi. Đây là lỗi hay gặp nhất khi fine-tune ở Lab 10.

**Trực giác:** chat template là một đoạn Jinja (ngôn ngữ mẫu của Python) nằm trong trường `chat_template` của `tokenizer_config.json`, và được chép vào khoá `tokenizer.chat_template` khi chuyển sang GGUF. Nó chèn các **special token**, là những token được thêm riêng vào vocab, mỗi cái đúng **một** id. Với Qwen2.5 (`added_tokens_decoder` trong `tokenizer_config.json` của Qwen2.5-0.5B-Instruct):

| id | Token | Vai trò |
| --- | --- | --- |
| 151643 | `<\|endoftext\|>` | pad\_token; cũng nằm trong eos của `generation_config.json` |
| 151644 | `<\|im_start\|>` | mở một lượt, theo sau là tên vai |
| 151645 | `<\|im_end\|>` | đóng một lượt; là eos\_token, model sinh ra nó để dừng |

Phần không dùng tool của template Qwen2.5 (bản chép trong `models/templates/Qwen-Qwen2.5-7B-Instruct.jinja` của llama.cpp; tóm tắt file `tokenizer_config.json` của bản 0,5B trên Hugging Face cho cùng cấu trúc: mặc định chèn system prompt của Qwen, bọc mỗi lượt bằng `<|im_start|>`/`<|im_end|>`, hỗ trợ `<tool_call>`):

```bash
{%- if messages[0]['role'] == 'system' %}
    {{- '<|im_start|>system\n' + messages[0]['content'] + '<|im_end|>\n' }}
{%- else %}
    {{- '<|im_start|>system\nYou are Qwen, created by Alibaba Cloud. You are a helpful assistant.<|im_end|>\n' }}
{%- endif %}
...
        {{- '<|im_start|>' + message.role + '\n' + message.content + '<|im_end|>' + '\n' }}
...
{%- if add_generation_prompt %}
    {{- '<|im_start|>assistant\n' }}
{%- endif %}
```

**Ví dụ tính tay:** câu "Thủ đô của Nhật là gì?" không có system.

1. Không có system nên template tự chèn `<|im_start|>system\nYou are Qwen, ...<|im_end|>\n`.
2. Lượt user: `<|im_start|>user\nThủ đô của Nhật là gì?<|im_end|>\n`.
3. `add_generation_prompt=True` thêm `<|im_start|>assistant\n` rồi dừng: chuỗi kết thúc giữa chừng, "mời" model viết lượt của assistant. Thiếu bước này, token hợp lý nhất tiếp theo có thể là một lượt user mới.

**Code 1** (render template thật bằng Jinja2, làm việc của `tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)` trong Quickstart của Qwen, rồi đối chiếu với llama-server):

```python
# s7_template.py — áp chat template thật của Qwen2.5 bằng Jinja2, giống tokenizer.apply_chat_template(tokenize=False)
from jinja2 import Environment

def render(path, messages, add_generation_prompt=True, **extra):
    env = Environment(trim_blocks=True, lstrip_blocks=True)   # bỏ xuống dòng/thụt lề thừa quanh {% %}
    env.filters["tojson"] = __import__("json").dumps
    def raise_exception(msg): raise ValueError(msg)
    t = env.from_string(open(path).read())
    return t.render(messages=messages, add_generation_prompt=add_generation_prompt,
                    raise_exception=raise_exception, **extra)

msgs = [{"role": "user", "content": "Thủ đô của Nhật là gì?"}]
s = render("qwen25.jinja", msgs)
print("=== Qwen2.5, khong co system ===");  print(repr(s))
print("=== Qwen2.5, co system ===")
print(render("qwen25.jinja", [{"role": "system", "content": "Trả lời ngắn."}] + msgs))
print("=== Qwen2.5, add_generation_prompt=False ===")
print(repr(render("qwen25.jinja", msgs, add_generation_prompt=False)))
print("=== Gemma 2 (cung cau hoi) ===")
print(repr(render("gemma2.jinja", msgs, bos_token="<bos>")))
try:
    render("gemma2.jinja", [{"role": "system", "content": "Trả lời ngắn."}] + msgs, bos_token="<bos>")
except ValueError as e:
    print("Gemma 2 + system ->", e)

# đối chiếu: llama-server (mục 6) áp template nằm trong file GGUF, có ra cùng chuỗi không?
import requests
srv = requests.post("http://localhost:8080/apply-template", json={"messages": msgs}).json()["prompt"]
print("trung voi llama-server /apply-template:", srv == s)
```

`qwen25.jinja` và `gemma2.jinja` là hai file `Qwen-Qwen2.5-7B-Instruct.jinja` và `google-gemma-2-2b-it.jinja` chép từ `models/templates/` của llama.cpp. Kết quả thật:

```bash
=== Qwen2.5, khong co system ===
'<|im_start|>system\nYou are Qwen, created by Alibaba Cloud. You are a helpful assistant.<|im_end|>\n<|im_start|>user\nThủ đô của Nhật là gì?<|im_end|>\n<|im_start|>assistant\n'
=== Qwen2.5, co system ===
<|im_start|>system
Trả lời ngắn.<|im_end|>
<|im_start|>user
Thủ đô của Nhật là gì?<|im_end|>
<|im_start|>assistant

=== Qwen2.5, add_generation_prompt=False ===
'<|im_start|>system\nYou are Qwen, created by Alibaba Cloud. You are a helpful assistant.<|im_end|>\n<|im_start|>user\nThủ đô của Nhật là gì?<|im_end|>\n'
=== Gemma 2 (cung cau hoi) ===
'<bos><start_of_turn>user\nThủ đô của Nhật là gì?<end_of_turn>\n<start_of_turn>model\n'
Gemma 2 + system -> System role not supported
trung voi llama-server /apply-template: True
```

Cùng một câu hỏi, hai họ model cần hai chuỗi khác hẳn: Qwen dùng `<|im_start|>`, gọi vai trả lời là `assistant` và tự thêm system; Gemma 2 dùng `<start_of_turn>`, gọi vai đó là `model` và từ chối vai system bằng một lỗi do chính template ném ra.

**Code 2** (special token là một token; gọi `/tokenize` của llama-server đang chạy tokenizer thật của Qwen2):

```python
# s7_tokens.py — special token là MỘT token; gõ cùng chữ đó như văn bản thường thì thành nhiều mảnh
import requests
URL = "http://localhost:8080/tokenize"          # llama-server đang chạy (mục 6)
text = "<|im_start|>user\nXin chào<|im_end|>"
for special in (True, False):
    toks = requests.post(URL, json={"content": text, "parse_special": special, "with_pieces": True}).json()["tokens"]
    print(f"parse_special={special}: {len(toks)} token ->", [(t["id"], t["piece"]) for t in toks][:8], "...")

# bọc nhầm template của họ khác (Gemma) cho Qwen: các thẻ không phải special token trong vocab Qwen
gemma_style = "<start_of_turn>user\nXin chào<end_of_turn>\n<start_of_turn>model\n"
toks = requests.post(URL, json={"content": gemma_style, "parse_special": True, "with_pieces": True}).json()["tokens"]
print(f"template Gemma dua cho Qwen: {len(toks)} token ->", [t["piece"] for t in toks][:8], "...")
```

Kết quả thật:

```bash
parse_special=True: 7 token -> [(151644, '<|im_start|>'), (872, 'user'), (198, '\n'), (55, 'X'), (258, 'in'), (139548, ' chào'), (151645, '<|im_end|>')] ...
parse_special=False: 17 token -> [(27, '<'), (91, '|'), (318, 'im'), (4906, '_start'), (91, '|'), (29, '>'), (872, 'user'), (198, '\n')] ...
template Gemma dua cho Qwen: 22 token -> ['<', 'start', '_of', '_turn', '>', 'user', '\n', 'X'] ...
```

**Hậu quả khi template sai** (mỗi dòng ứng với một kết quả ở trên):

- **Quên `add_generation_prompt`:** chuỗi dừng sau `<|im_end|>` của user; model phải tự đoán lượt sau là của ai.
- **Special token bị tách thành chữ thường:** 7 token thành 17. Model chưa từng thấy dãy `<`, `|`, `im`, `_start` làm dấu ranh giới lượt, và cũng không bao giờ sinh ra được token dừng 151645 theo cách đó. Lỗi này hay gặp khi tự ghép chuỗi rồi tokenize với cờ tắt special.
- **Dùng template của họ khác:** thẻ của Gemma chỉ là chữ thường với Qwen (22 token). Model vẫn sinh chữ, nhưng ranh giới lượt nó đã học không còn, nên có thể không dừng hoặc lẫn vai.
- **Fine-tune với template A, chạy với template B:** adapter học cách trả lời sau đúng chuỗi A. Khi chạy Ollama với `TEMPLATE` tự viết khác A, phần đã học không được kích hoạt đúng.
- **System prompt ẩn:** với Qwen2.5, không gửi system không có nghĩa là không có system; template tự chèn "You are Qwen...". Khi so model gốc và model fine-tune, hãy giữ cùng system cho cả hai.

**Liên hệ LLM:** Bài giảng 2 che loss phần prompt, tức mọi token từ đầu chuỗi tới hết `<|im_start|>assistant\n`; ranh giới đó do template quyết định. Tuần 16 trở đi, khi model gọi tool, nhánh `tools` của cùng template này (các thẻ `<tools>`, `<tool_call>`, `<tool_response>`) là thứ biến một lời gọi hàm thành token.

### 8. Trần băng thông và cách đo thật: prefill tok/s khác decode tok/s

**Vì sao cần:** Tuần 12 đã cho công thức trần. Lab 9 yêu cầu đặt số đo thật cạnh trần và giải thích khoảng cách. Muốn vậy cần ba thứ mà bài trước chưa có: kích thước file thật (mục 4, không phải N × 4 bit), số đo tách prefill và decode (mục 6), và băng thông thật của máy đang đo.

**Trực giác:** **decode** sinh mỗi lần một token và đọc toàn bộ trọng số, nên decode tok/s ≤ BW / kích thước file. **Prefill** đọc trọng số một lần cho cả trăm token prompt, nên prefill tok/s vượt xa trần đó; nó bị giới hạn bởi FLOPs (khoảng 2N mỗi token, Tuần 11). Hai con số trả lời hai câu khác nhau: prefill quyết định phải chờ bao lâu mới thấy chữ đầu tiên (prompt dài thì chờ lâu), decode quyết định chữ chạy ra nhanh cỡ nào.

**Ví dụ số tính tay** (Qwen2.5-1.5B-Instruct Q4\_K\_M, file thật 1,12 GB):

1. Trần decode RTX 5060: 448 / 1,12 = 400 token/giây; M3: 100 / 1,12 ≈ 89 token/giây.
2. Prompt 1000 token, prefill đo được giả sử 2000 tok/s: chờ 0,5 s mới có token đầu. Sinh 200 token ở 100 tok/s: thêm 2 s. Tổng 2,5 s; chia 200 / 2,5 = 80 "token/giây" nếu đo bằng đồng hồ từ lúc gửi đến lúc xong: con số này lẫn hai pha.
3. Ngược lại, từ số đo suy ra băng thông hiệu dụng: tg × kích thước. Chia cho BW của máy là ra "% trần" Lab 9 cần.

**Công thức** (S = byte file trọng số, N = số tham số, F = FLOP/s đỉnh):

```latex
\text{decode tok/s} \le \frac{BW}{S}, \qquad \text{prefill tok/s} \lesssim \frac{F}{2N}, \qquad \text{\% trần} = \frac{\text{tg} \times S}{BW}
```

**Code** (python + numpy; dùng số `llama-bench` thật của mục 6):

```python
# s8_ceiling.py — (a) đo băng thông CPU sandbox, (b) so tg đo bằng llama-bench với trần BW / kích thước,
#                 (c) bảng trần decode cho máy học viên, (d) suy ngược BW, (e) prefill theo FLOPs
import time, numpy as np
MiB, GiB = 2**20, 2**30

# (a) băng thông hiệu dụng: nhân ma trận-vector 268 MB như decode (giống s4_decode_speed.py tuần 12)
rng = np.random.default_rng(0)
W = rng.standard_normal((8192, 8192), dtype=np.float32); x = rng.standard_normal(8192, dtype=np.float32)
ts = []
for _ in range(15):
    t0 = time.perf_counter(); W @ x; ts.append(time.perf_counter() - t0)
bw = W.nbytes / sorted(ts)[7]
print(f"(a) CPU sandbox: ~{bw / 1e9:.1f} GB/s hieu dung")

# (b) số đo llama-bench thật trên sandbox (2 luồng), model cùng hình dạng Qwen2.5-0.5B
bench = {"F16": (942.43, 189.06, 13.98), "Q8_0": (500.79, 177.65, 20.37), "Q4_K_M": (373.71, 172.61, 21.48)}
for q, (size_mib, pp, tg) in bench.items():
    ceil = bw / (size_mib * MiB)
    print(f"(b) {q:6s} {size_mib:7.1f} MiB | pp128 {pp:6.1f} tok/s | tg32 {tg:5.1f} tok/s | "
          f"tran {ceil:5.1f} tok/s | dat {tg / ceil:4.0%} tran")

# (c) trần decode = BW / kích thước file (GiB thật từ nguồn; 0.5B đo ở đây)
sizes = {"Qwen2.5-0.5B": {"Q8_0": 500.79 / 1024, "Q4_K_M": 373.71 / 1024},
         "Qwen2.5-1.5B": {"Q8_0": 1.89e9 / GiB, "Q4_K_M": 1.12e9 / GiB},
         "Llama-3.1-8B": {"F16": 14.96, "Q8_0": 7.95, "Q4_K_M": 4.58}}
machines = {"RTX 5060 8 GB": (448e9, 8), "M3 16 GB": (100e9, 16)}
spare = 2.0
print("\n(c) tran decode (tok/s); '-' = khong vua (chua ~2 GiB cho KV cache, he dieu hanh)")
for m, fmts in sizes.items():
    for q, g in fmts.items():
        cells = [f"{name}: " + (f"{b / (g * GiB):6.1f}" if g + spare <= mem else "     -")
                 for name, (b, mem) in machines.items()]
        print(f"    {m:13s} {q:6s} {g:6.2f} GiB | " + " | ".join(cells))

# (d) ngược lại: từ tg đo được suy ra băng thông hiệu dụng (README llama-quantize, Llama-3.1-8B, phần cứng không ghi)
for q, gib, tg in [("F16", 14.96, 29.17), ("Q8_0", 7.95, 50.93), ("Q4_K_M", 4.58, 71.93)]:
    print(f"(d) Llama-3.1-8B {q:6s}: {tg:5.2f} tok/s x {gib:5.2f} GiB = {tg * gib * GiB / 1e9:5.0f} GB/s doc moi giay")

# (e) prefill bị giới hạn bởi FLOPs: ~2N FLOP mỗi token (Tuần 11)
N = 494.03e6
for q, (size_mib, pp, tg) in bench.items():
    print(f"(e) {q:6s}: prefill {pp:6.1f} tok/s x 2N = {pp * 2 * N / 1e9:5.0f} GFLOP/s; decode {tg * 2 * N / 1e9:4.0f} GFLOP/s")
```

Kết quả thật:

```bash
(a) CPU sandbox: ~39.2 GB/s hieu dung
(b) F16      942.4 MiB | pp128  189.1 tok/s | tg32  14.0 tok/s | tran  39.6 tok/s | dat  35% tran
(b) Q8_0     500.8 MiB | pp128  177.7 tok/s | tg32  20.4 tok/s | tran  74.6 tok/s | dat  27% tran
(b) Q4_K_M   373.7 MiB | pp128  172.6 tok/s | tg32  21.5 tok/s | tran 100.0 tok/s | dat  21% tran

(c) tran decode (tok/s); '-' = khong vua (chua ~2 GiB cho KV cache, he dieu hanh)
    Qwen2.5-0.5B  Q8_0     0.49 GiB | RTX 5060 8 GB:  853.1 | M3 16 GB:  190.4
    Qwen2.5-0.5B  Q4_K_M   0.36 GiB | RTX 5060 8 GB: 1143.3 | M3 16 GB:  255.2
    Qwen2.5-1.5B  Q8_0     1.76 GiB | RTX 5060 8 GB:  237.0 | M3 16 GB:   52.9
    Qwen2.5-1.5B  Q4_K_M   1.04 GiB | RTX 5060 8 GB:  400.0 | M3 16 GB:   89.3
    Llama-3.1-8B  F16     14.96 GiB | RTX 5060 8 GB:      - | M3 16 GB:      -
    Llama-3.1-8B  Q8_0     7.95 GiB | RTX 5060 8 GB:      - | M3 16 GB:   11.7
    Llama-3.1-8B  Q4_K_M   4.58 GiB | RTX 5060 8 GB:   91.1 | M3 16 GB:   20.3
(d) Llama-3.1-8B F16   : 29.17 tok/s x 14.96 GiB =   469 GB/s doc moi giay
(d) Llama-3.1-8B Q8_0  : 50.93 tok/s x  7.95 GiB =   435 GB/s doc moi giay
(d) Llama-3.1-8B Q4_K_M: 71.93 tok/s x  4.58 GiB =   354 GB/s doc moi giay
(e) F16   : prefill  189.1 tok/s x 2N =   187 GFLOP/s; decode   14 GFLOP/s
(e) Q8_0  : prefill  177.7 tok/s x 2N =   176 GFLOP/s; decode   20 GFLOP/s
(e) Q4_K_M: prefill  172.6 tok/s x 2N =   171 GFLOP/s; decode   21 GFLOP/s
```

Cách đọc:

- **(a) dao động mạnh.** Chạy dòng (a) năm lần trong cùng buổi ra 24,0; 38,4; 39,2; 39,9; 46,1 GB/s, vì sandbox dùng chung máy với người khác. Với mức 24 GB/s thì F16 đạt khoảng 58% trần, còn với 39 GB/s là 35%. Luôn đo vài lần và ghi cả khoảng dao động.
- **(b) model càng nhỏ, % trần càng thấp.** File Q4\_K\_M nhỏ hơn F16 2,5 lần, nhưng tg chỉ nhanh hơn 1,5 lần: phần giải nén Q4/Q5 trên 2 nhân CPU và chi phí cố định mỗi token (attention, softmax trên 151.936 logit, đọc KV cache) không nhỏ đi theo file.
- **(c) các trần trên 400 tok/s của model 0,5B và 1,5B không đạt được**: ở cỡ này chi phí gọi kernel chiếm phần lớn, như dòng GPT Lab 5 của Tuần 12. Trần có ích nhất với model 3–8B. Llama-3.1-8B Q8\_0 không vừa RTX 5060 khi chừa 2 GiB, đúng kết luận Tuần 12.
- **(d)** README của llama-quantize không ghi phần cứng, nhưng số đo của họ tương ứng 354–469 GB/s đọc trọng số mỗi giây, nên máy đó có băng thông ít nhất cỡ đó. Cùng xu hướng với (b): file nhỏ đi thì tốc độ tăng chậm hơn kích thước giảm.
- **(e)** prefill tính được khoảng 170–190 GFLOP/s, gấp 9–13 lần decode trên cùng CPU: cùng một máy, hai pha bị hai thứ khác nhau giới hạn.

**Cách đo trong Lab 9:** dùng `llama-bench` (cột `pp512`, `tg128`) cho llama.cpp; với MLX, `generate(..., verbose=True)` in riêng hai dòng "Prompt: ... tokens-per-sec" và "Generation: ... tokens-per-sec" (theo mlx\_lm/generate.py), tức cũng tách prefill và decode. Đo ít nhất 3 lần, cùng prompt, cùng số token sinh, đóng các ứng dụng nặng. Báo cáo `tg` kèm `% trần = tg × kích thước file / BW`.

**Liên hệ LLM:** các dịch vụ API thường báo hai số tương tự: thời gian tới token đầu tiên (do prefill) và tốc độ sinh (do decode). Khi agent ở Tuần 16 nhồi kết quả tool dài vào prompt, phần chờ prefill mới là phần tăng, còn tốc độ decode gần như không đổi.

### 9. Gọi model qua API kiểu OpenAI bằng Python requests

**Vì sao cần:** từ Tuần 16, agent của bạn là một vòng lặp Python gọi model nhiều lần. Chấm 50 câu ở Lab 10 cũng vậy. Bạn không muốn viết lại code mỗi khi đổi từ llama.cpp sang Ollama hay MLX.

**Trực giác:** cả ba công cụ đều mở một server HTTP nói cùng "ngôn ngữ" với API của OpenAI: gửi `POST /v1/chat/completions` với danh sách `messages`, nhận về JSON có `choices[0].message.content` và `usage`. Server tự áp chat template (mục 7), nên bạn gửi tin nhắn, không gửi chuỗi đã bọc. Đổi công cụ chỉ là đổi địa chỉ:

| Công cụ | Lệnh bật | Địa chỉ mặc định | Nguồn |
| --- | --- | --- | --- |
| llama.cpp | `llama-server -m file.gguf` | `http://localhost:8080/v1` | README `tools/server` (mục `POST /v1/chat/completions`) |
| Ollama | chạy nền sau khi cài | `http://localhost:11434/v1/` | `docs/api/openai-compatibility.mdx`: "The client requires an API key value, but Ollama ignores it" |
| MLX LM | `mlx_lm.server --model <repo>` | `http://localhost:8080` | `mlx_lm/SERVER.md`: "intended to be similar to the OpenAI chat API", không khuyên dùng cho production |

**Ví dụ tính tay:** API không nhớ gì giữa hai lần gọi.

1. Lượt 1 gửi 1 message, server tính `prompt_tokens` cho chuỗi đã bọc template.
2. Lượt 2 phải gửi lại cả 3 message (user, assistant, user); `prompt_tokens` tăng theo toàn bộ lịch sử.
3. Với agent chạy 20 bước, mỗi bước gửi lại tất cả bước trước, nên prompt và thời gian prefill (mục 8) lớn dần.

**Code** (`requests` thuần, không cần gói `openai`; chạy vào llama-server của mục 6):

```python
# s9_api.py — gọi model local qua API kiểu OpenAI bằng requests (llama-server :8080, Ollama :11434/v1, mlx_lm.server :8080)
import json, time, requests
BASE = "http://localhost:8080/v1"           # Ollama: "http://localhost:11434/v1"

def chat(messages, max_tokens=32, temperature=0.0, model="local"):
    r = requests.post(f"{BASE}/chat/completions", timeout=120, json={
        "model": model, "messages": messages,
        "max_tokens": max_tokens, "temperature": temperature})
    r.raise_for_status()
    return r.json()

t0 = time.perf_counter()
out = chat([{"role": "system", "content": "Trả lời ngắn."},
            {"role": "user", "content": "Thủ đô của Nhật là gì?"}])
dt = time.perf_counter() - t0
print("cac khoa cua phan hoi:", sorted(out.keys()))
print("finish_reason:", out["choices"][0]["finish_reason"])
print("usage:", out["usage"])
print("noi dung (30 ky tu dau):", repr(out["choices"][0]["message"]["content"][:30]))
u = out["usage"]
print(f"tong thoi gian {dt:.2f} s -> {u['completion_tokens'] / dt:.1f} token sinh/giay (gom ca prefill va HTTP)")
if "timings" in out:                                       # trường riêng của llama-server, không có trong OpenAI
    tm = out["timings"]
    print(f"llama-server tu do: prefill {tm['prompt_per_second']:.1f} tok/s, decode {tm['predicted_per_second']:.1f} tok/s")

# hội thoại nhiều lượt: API không nhớ gì, client phải gửi lại toàn bộ lịch sử
hist = [{"role": "user", "content": "Tên tôi là An."}]
hist.append(chat(hist, max_tokens=8)["choices"][0]["message"])
hist.append({"role": "user", "content": "Tên tôi là gì?"})
print("luot 2 gui", len(hist), "message, prompt_tokens =", chat(hist, max_tokens=8)["usage"]["prompt_tokens"])

# stream=True: server gửi từng mảnh theo kiểu SSE ("data: {...}"), đo được thời gian tới token đầu (prefill)
t0 = time.perf_counter(); first = None; n = 0
with requests.post(f"{BASE}/chat/completions", stream=True, timeout=120, json={
        "model": "local", "stream": True, "max_tokens": 32, "temperature": 0.0,
        "messages": [{"role": "user", "content": "Kể tên ba thành phố. " * 40}]}) as r:
    for line in r.iter_lines():
        if not line.startswith(b"data: ") or line == b"data: [DONE]":
            continue
        delta = json.loads(line[6:])["choices"][0]["delta"]
        if delta.get("content"):
            n += 1
            first = first or time.perf_counter() - t0
total = time.perf_counter() - t0
print(f"stream: token dau sau {first:.2f} s, {n} manh trong {total:.2f} s, "
      f"decode ~{(n - 1) / (total - first):.1f} manh/giay")
```

Kết quả thật (lần chạy thứ hai vào cùng server):

```bash
cac khoa cua phan hoi: ['choices', 'created', 'id', 'model', 'object', 'system_fingerprint', 'timings', 'usage']
finish_reason: length
usage: {'completion_tokens': 32, 'prompt_tokens': 26, 'total_tokens': 58, 'prompt_tokens_details': {'cached_tokens': 25}}
noi dung (30 ky tu dau): ' ineligible ineligible𝗗𝗗 mailb'
tong thoi gian 1.43 s -> 22.4 token sinh/giay (gom ca prefill va HTTP)
llama-server tu do: prefill 20.1 tok/s, decode 22.6 tok/s
luot 2 gui 3 message, prompt_tokens = 57
stream: token dau sau 1.85 s, 32 manh trong 3.29 s, decode ~21.4 manh/giay
```

Cách đọc:

- **Nội dung vô nghĩa** vì trọng số ngẫu nhiên (mục 6). `finish_reason: length` nghĩa là bị cắt ở `max_tokens`, đúng dấu hiệu của model không biết dừng ở mục 2. Model thật trả lời xong sẽ cho `stop`.
- **`cached_tokens: 25`**: ở lần chạy đầu, số này là 0 và prefill đo được 145,5 tok/s. Lần thứ hai, server nhận ra 25/26 token prompt trùng lần trước nên dùng lại KV cache của chúng (Tuần 12 mục 2), chỉ prefill 1 token; vì thế con số "prefill 20,1 tok/s" không có ý nghĩa. Muốn đo prefill thật, dùng `llama-bench` hoặc đổi prompt mỗi lần.
- **Đo bằng đồng hồ phía client** (22,4 tok/s) lẫn prefill và thời gian HTTP. Trường `timings` là của riêng llama-server, không có trong đặc tả OpenAI, nên code kiểm `if "timings" in out` trước khi dùng.
- **Lượt 2 gửi 3 message, 57 token prompt** so với 26 token của lần gọi đầu: cả lịch sử đi lại qua dây.
- **Stream:** prompt sau khi bọc template dài 310 token (đếm bằng /tokenize), token đầu tới sau 1,85 s, tức khoảng 310 / 1,85 ≈ 168 tok/s prefill, khớp pp128 của mục 6, sau đó các mảnh tới đều khoảng 21 mảnh/giây, khớp `tg32` của `llama-bench` ở mục 6.

**Liên hệ LLM:** hàm `chat(messages)` này là viên gạch đầu tiên của agent ở Tuần 16: agent là một vòng `while` gọi `chat`, đọc trả lời, chạy tool, nối kết quả vào `messages` rồi gọi lại. API cũng nhận danh sách `tools`; server đưa chúng vào nhánh `tools` của chat template (mục 7). Vì mỗi lượt gửi lại toàn bộ lịch sử, prompt cache như `cached_tokens` ở trên là thứ giữ cho agent không chậm dần.

### Hiểu lầm thường gặp

- **"Model mở là open source, muốn làm gì cũng được."** Phần lớn chỉ là open weights, kèm giấy phép riêng. Llama 3.2 bắt ghi "Built with Llama" và đặt "Llama" ở đầu tên model phái sinh; Qwen2.5-3B dùng qwen-research trong khi 1,5B và 7B là Apache 2.0 (mục 1). Đọc dòng License của đúng repo mình tải.
- **"Tải model Qwen2.5-7B về là chat được."** Đó là bản base; model card ghi không khuyên dùng để hội thoại. Chat dùng bản `-Instruct` (mục 2).
- **"Q4\_K\_M là 4 bit, nên file bằng N × 0,5 byte."** Q4\_K đã là 4,5 bit, Q4\_K\_M trộn thêm Q6\_K nên là 4,89 bit trên Llama-3.1-8B, và 6,35 bit trên model cùng hình dạng Qwen2.5-0.5B vì 896 không chia hết cho 256 (mục 4). Với model nhỏ, đọc dung lượng trên trang Files.
- **"GGUF, safetensors, MLX là ba kiểu lượng tử."** Đó là ba cách đóng gói file. safetensors thường chứa bf16; MLX dùng lại safetensors cộng khoá `quantization` trong `config.json`; GGUF ghi kiểu lượng tử theo từng tensor và gói cả tokenizer, template (mục 3–5).
- **"Ollama và llama.cpp tự biết cách bọc câu hỏi, không cần quan tâm template."** Chỉ đúng khi template nằm sẵn và đúng trong file. GGUF tự tạo sau fine-tune, hay `TEMPLATE` tự viết trong Modelfile, có thể khác template lúc train; model vẫn chạy nhưng trả lời kém (mục 7).
- **"Gõ `<|im_start|>` vào prompt là được special token."** Chỉ khi tokenizer được phép nhận special token. Tắt đi thì 7 token thành 17 mảnh chữ thường (mục 7).
- **"Prefill nhanh hơn trần băng thông nghĩa là tôi đo sai."** Trần BW / kích thước chỉ áp cho decode. Prefill dùng một lần đọc trọng số cho cả trăm token, nên nhanh hơn 8–13 lần trên cùng CPU (mục 6, 8).
- **"File nhỏ đi 2,5 lần thì sinh nhanh lên 2,5 lần."** Trên sandbox chỉ nhanh lên 1,5 lần (F16 → Q4\_K\_M); số của llama.cpp cho Llama-3.1-8B cũng cho thấy điều tương tự. Chi phí giải nén và phần việc cố định mỗi token không nhỏ đi theo file (mục 8).
- **"Đo một lần là đủ."** Băng thông sandbox đo năm lần ra từ 24 đến 46 GB/s; prompt cache của server làm số prefill lần hai vô nghĩa (mục 8, 9). Đo ít nhất 3 lần, cùng điều kiện, ghi cả khoảng.
- **"API nhớ cuộc hội thoại."** Mỗi lần gọi là độc lập; client gửi lại toàn bộ `messages` (26 → 57 token prompt ở mục 9).

**Nguồn đã mở khi viết bài này** (21–22/10/2026). Trang Hugging Face: [collection Qwen2.5](https://huggingface.co/collections/Qwen/qwen25) · [Qwen2.5-7B](https://huggingface.co/Qwen/Qwen2.5-7B) · [Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct) và [tab Files](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/tree/main) (`config.json`, `generation_config.json`, `tokenizer_config.json`) · [Qwen2.5-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) · [Qwen2.5-3B-Instruct](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct) · [Qwen2.5-7B-Instruct](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct) · [Qwen2.5-1.5B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) · [OLMo-2-0425-1B-Instruct](https://huggingface.co/allenai/OLMo-2-0425-1B-Instruct) · [Hugging Face: GGUF](https://huggingface.co/docs/hub/gguf). Repo GitHub (đọc bản clone ngày 21–22/10/2026): [llama.cpp](https://github.com/ggml-org/llama.cpp) commit `0a1ef30` (`gguf-py/gguf/constants.py`, `tools/quantize/README.md`, `tools/quantize/quantize.cpp`, `src/llama-quant.cpp`, `tools/llama-bench/README.md`, `tools/server/README.md`, `docs/build.md`, `models/templates/`) · [safetensors](https://github.com/huggingface/safetensors) README · [mlx-lm](https://github.com/ml-explore/mlx-lm) (`README.md`, `mlx_lm/SERVER.md`, `mlx_lm/utils.py`, `mlx_lm/generate.py`) · [Ollama](https://github.com/ollama/ollama) (`docs/modelfile.mdx`, `docs/api/openai-compatibility.mdx`) · [Qwen3](https://github.com/QwenLM/Qwen3) README · [llama-models](https://github.com/meta-llama/llama-models) (Llama 3.2 `LICENSE`, `MODEL_CARD.md`) · [DeepSeek-R1](https://github.com/deepseek-ai/DeepSeek-R1) README · [mistral-inference](https://github.com/mistralai/mistral-inference) README · [gemma](https://github.com/google-deepmind/gemma) README · [OLMo](https://github.com/allenai/OLMo) README. Không mở được (yêu cầu truy cập bị từ chối): model card DeepSeek-R1-Distill-Qwen-1.5B, model card Mistral, trang điều khoản và model card Gemma 4, docs Mistral; các ô tương ứng trong bảng mục 1 lấy từ README GitHub hoặc ghi rõ là chưa kiểm.

## Bài giảng 2 — SFT và LoRA: dạy model mở làm việc mới

Mục tiêu: lấy một model mở có sẵn (ví dụ Qwen2.5-1.5B) và dạy nó trả lời theo kiểu bạn muốn, trên một máy 8 GB. Cần ba ý: SFT là gì và dữ liệu trông ra sao (mục 1–3), vì sao full fine-tune không vừa máy (mục 4), và LoRA/QLoRA làm nó vừa bằng cách nào (mục 5–7). Mục 8–9 là chọn siêu tham số và chấm điểm, mục 10 nối sang tuần 14.

Mọi code dưới đây là numpy (thêm scipy ở mục 7), chạy được trên CPU; phần "Kết quả thật" là output in ra khi chạy. Bài dựa trên ba thứ đã học: cross-entropy và train loop (tuần 10), bộ nhớ AdamW 16 byte/tham số cùng grad accumulation/checkpointing (tuần 11, Bài giảng 2), và lượng tử hóa theo nhóm (tuần 12, Bài giảng 2).

### 1. SFT: vẫn là đoán token kế tiếp, chỉ đổi dữ liệu

**Vì sao cần:** model base chỉ được train để nối tiếp văn bản trên internet. Hỏi nó "Thủ đô Nhật là gì?", nó có thể viết tiếp thêm ba câu hỏi nữa thay vì trả lời. Muốn nó trả lời như một trợ lý, phải cho nó xem nhiều ví dụ hỏi–đáp. Bài [InstructGPT](https://arxiv.org/abs/2203.02155) (Ouyang và cộng sự, 2022) làm đúng việc đó ở bước đầu: fine-tune GPT-3 có giám sát trên các câu trả lời mẫu do người gán nhãn viết (SFT, supervised fine-tuning), rồi mới tới bước RLHF. Người chấm thích output của InstructGPT 1,3B hơn GPT-3 175B, dù nhỏ hơn khoảng 100 lần.

**Trực giác:** SFT không có thuật toán mới. Vẫn là vòng train của tuần 10: đưa chuỗi token vào, đoán token kế tiếp, lấy cross-entropy, backward, bước optimizer. Chỉ khác ở chỗ dữ liệu: thay vì văn bản thô, mỗi mẫu là một cặp (prompt, response) được ghép thành một chuỗi theo chat template. Model học rằng sau `<asst>` thì phải là câu trả lời, rồi `<eos>` để dừng.

**Ví dụ số tính tay:** mẫu `<user> thu_do_Nhat? <asst> Tokyo <eos>` có 5 token, cho 4 vị trí cần đoán. Giả sử model gán cho token đúng các xác suất 0,2; 0,1; 0,05; 0,5.

1. Loss từng vị trí là −ln p: 1,609; 2,303; 2,996; 0,693.
2. Loss của mẫu là trung bình: (1,609 + 2,303 + 2,996 + 0,693) / 4 = 1,900.
3. Đây đúng là cross-entropy của tuần 10. Mục 3 sẽ hỏi: có nên tính cả hai vị trí đầu không? Đích của chúng là thu\_do\_Nhat? và \<asst>, tức thuộc phần prompt.

**Công thức** (cùng công thức tuần 10, chỉ khác tập dữ liệu D gồm các chuỗi hội thoại):

```latex
\mathcal{L}_{\text{SFT}}(\theta) = -\frac{1}{T-1}\sum_{t=1}^{T-1} \log p_\theta(x_{t+1} \mid x_1,\dots,x_t), \qquad x \sim D
```

**Code** (numpy; model đồ chơi: logits = W1\[token ngay trước\] + W2\[token trước nữa\], đủ để nhớ câu hỏi):

```python
# s1_sft.py — SFT = vòng train next-token của tuần 10, chỉ đổi dữ liệu
import numpy as np
vocab = ["<user>", "<asst>", "thu_do_Phap?", "thu_do_Nhat?", "Paris", "Tokyo", "<eos>"]
tid = {t: i for i, t in enumerate(vocab)}
V = len(vocab)

# "model" đồ chơi: logits = W1[token ngay trước] + W2[token trước nữa]
rng = np.random.default_rng(0)
W1 = rng.normal(0, 0.1, (V, V)); W2 = rng.normal(0, 0.1, (V, V))

data = [["<user>", "thu_do_Phap?", "<asst>", "Paris", "<eos>"],   # cặp (prompt, response)
        ["<user>", "thu_do_Nhat?", "<asst>", "Tokyo", "<eos>"]]

def softmax(z):
    z = z - z.max(-1, keepdims=True); e = np.exp(z); return e / e.sum(-1, keepdims=True)

def step(seq, lr=0.5):
    global W1, W2
    ids = np.array([tid[t] for t in seq])
    a, b, y = ids[1:-1], ids[:-2], ids[2:]          # đoán token t từ 2 token trước nó
    p = softmax(W1[a] + W2[b])
    loss = -np.log(p[np.arange(len(y)), y]).mean()  # cross-entropy, y hệt tuần 10
    g = p.copy(); g[np.arange(len(y)), y] -= 1; g /= len(y)
    np.add.at(W1, a, -lr * g); np.add.at(W2, b, -lr * g)
    return loss

def generate(prompt, n=2):
    out = list(prompt)
    for _ in range(n):
        p = softmax(W1[tid[out[-1]]] + W2[tid[out[-2]]])
        out.append(vocab[p.argmax()])
    return " ".join(out[len(prompt):])

q = ["<user>", "thu_do_Nhat?", "<asst>"]
print("truoc SFT:", generate(q))
for it in range(301):
    l = np.mean([step(s) for s in data])
    if it in (0, 30, 300):
        print(f"vong {it:3d}: loss = {l:.3f}")
print("sau SFT:  ", generate(q))
```

Kết quả thật:

```bash
truoc SFT: Paris <eos>
vong   0: loss = 1.861
vong  30: loss = 0.100
vong 300: loss = 0.008
sau SFT:   Tokyo <eos>
```

Trước SFT, model ngẫu nhiên trả lời sai (Paris cho câu hỏi về Nhật). Sau 300 vòng, nó trả lời đúng và biết dừng bằng `<eos>`. Không có dòng nào của vòng train khác tuần 10.

**Liên hệ LLM:** các model "-Instruct" bạn tải ở Bài giảng 1 (ví dụ Qwen2.5-1.5B-Instruct) là model base đã qua SFT và thường thêm một bước tối ưu theo sở thích người dùng. Khi bạn tự SFT ở Lab 10, bạn chạy lại đúng bước đầu của quy trình InstructGPT, trên dữ liệu của riêng bạn.

### 2. Dữ liệu hội thoại: JSONL và các định dạng được chấp nhận

**Vì sao cần:** công cụ train đọc dữ liệu theo một khuôn cố định. Sai tên khóa (`message` thay vì `messages`) hoặc một mẫu trải ra nhiều dòng là lỗi hay gặp nhất ở Lab 10, và nó thường hiện ra sau khi đã chờ tải model.

**Trực giác:** JSONL là file văn bản, mỗi dòng là một object JSON, tức một mẫu. Một hội thoại là danh sách `messages`, mỗi phần tử có `role` (`system`, `user`, `assistant`) và `content`. Công cụ sẽ áp chat template của model (Bài giảng 1) để biến danh sách đó thành một chuỗi token. Hai công cụ của Lab 10 chấp nhận các khuôn sau:

| Khuôn | Một dòng mẫu | [mlx\_lm.lora](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md) | [TRL SFTTrainer](https://huggingface.co/docs/trl/main/en/sft_trainer) |
| --- | --- | --- | --- |
| Hội thoại | `{"messages": [{"role": "user", ...}, {"role": "assistant", ...}]}` | `chat` | conversational language modeling |
| Hỏi–đáp | `{"prompt": "...", "completion": "..."}` | `completions` | standard prompt-completion |
| Hỏi–đáp dạng hội thoại | `{"prompt": [{"role": "user", ...}], "completion": [{"role": "assistant", ...}]}` | không liệt kê | conversational prompt-completion |
| Văn bản thô | `{"text": "..."}` | `text` | standard language modeling |
| Có gọi hàm | `messages` có `tool_calls` + danh sách `tools` | `tools` | (không xét ở bài này) |

Với mlx\_lm, thư mục dữ liệu cần `train.jsonl` (bắt buộc khi `--train`), `valid.jsonl` (không bắt buộc; có thì in validation loss) và `test.jsonl` (bắt buộc khi `--test`); khuôn được tự nhận ra. TRL nhận thêm dữ liệu đã tokenize sẵn (cột `input_ids`).

**Ví dụ số tính tay:** một hội thoại 4 lượt: user 10 token, assistant 20, user 8, assistant 30 (số token giả định). Có bao nhiêu token được tính loss?

1. Không che gì: 10 + 20 + 8 + 30 = 68 token (bỏ qua token của template).
2. TRL `assistant_only_loss=True`: mọi lượt assistant, 20 + 30 = 50 token.
3. mlx\_lm `--mask-prompt` với khuôn `chat`: tài liệu ghi tin nhắn cuối được coi là completion, nên chỉ 30 token. Lượt assistant đầu chỉ đóng vai ngữ cảnh.

**Công thức** (m\_t = 1 nếu token t được tính loss, 0 nếu bị che):

```latex
N_{\text{loss}} = \sum_{t} m_t, \qquad m_t \in \{0, 1\}
```

**Code** (python thuần, không cần thư viện): viết mỗi khuôn một dòng, đọc lại từng dòng và nhận dạng. File thật nên dùng một khuôn duy nhất; ở đây trộn để so sánh.

```python
# s2_data.py — viết và kiểm một file JSONL hội thoại, nhận dạng định dạng
import json

rows = [
    {"messages": [{"role": "user", "content": "Đổi 3 km ra mét."},
                  {"role": "assistant", "content": "3 km = 3000 m."}]},                 # chat / conversational LM
    {"prompt": "Đổi 5 kg ra gam.", "completion": "5 kg = 5000 g."},                    # completions / prompt-completion
    {"text": "Hỏi: Đổi 2 giờ ra phút. Đáp: 120 phút."},                                # text / language modeling
    {"prompt": [{"role": "user", "content": "Đổi 1 lít ra ml."}],
     "completion": [{"role": "assistant", "content": "1 lít = 1000 ml."}]},          # TRL: conversational prompt-completion
]
with open("train.jsonl", "w", encoding="utf-8") as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")                              # MỖI MẪU MỘT DÒNG

def kind(r):
    if "messages" in r: return "messages (mlx: chat | TRL: conversational LM)"
    if "prompt" in r and isinstance(r["prompt"], list): return "prompt/completion dang list (TRL: conversational prompt-completion; mlx khong liet ke)"
    if "prompt" in r: return "prompt/completion (mlx: completions | TRL: standard prompt-completion)"
    if "text" in r: return "text (mlx: text | TRL: standard LM)"
    return "KHONG NHAN RA"

with open("train.jsonl", encoding="utf-8") as f:
    for i, line in enumerate(f):
        r = json.loads(line)                                                          # dòng hỏng sẽ báo lỗi ở đây
        print(i, kind(r))

# đếm token "có tính loss" cho hội thoại nhiều lượt (số token giả định: 10, 20, 8, 30)
turns = [("user", 10), ("assistant", 20), ("user", 8), ("assistant", 30)]
print("khong che       :", sum(n for _, n in turns))
print("chi assistant   :", sum(n for r, n in turns if r == "assistant"))
print("chi tin cuoi    :", turns[-1][1])
```

Kết quả thật:

```bash
0 messages (mlx: chat | TRL: conversational LM)
1 prompt/completion (mlx: completions | TRL: standard prompt-completion)
2 text (mlx: text | TRL: standard LM)
3 prompt/completion dang list (TRL: conversational prompt-completion; mlx khong liet ke)
khong che       : 68
chi assistant   : 50
chi tin cuoi    : 30
```

**Liên hệ LLM:** cùng một file `messages` dùng được cho cả hai công cụ, nên Lab 10 chỉ cần một bộ dữ liệu. TRL tự áp chat template khi dữ liệu là dạng hội thoại. Vì vậy template lúc train và lúc chạy (Ollama, llama.cpp, MLX ở Bài giảng 1) phải là một; lệch template thì model đã train sẽ thấy những token đánh dấu lượt mà nó chưa từng học.

### 3. Che loss phần prompt: nhãn -100

**Vì sao cần:** nếu tính loss trên cả chuỗi, model cũng được train để viết ra câu hỏi của người dùng, thứ nó không bao giờ phải viết. Tệ hơn, khi prompt dài (một đoạn văn bản cần tóm tắt) và câu trả lời ngắn, phần lớn tín hiệu loss đến từ prompt, và câu trả lời, thứ ta muốn dạy, chỉ chiếm một phần nhỏ.

**Trực giác:** giữ nguyên forward trên cả chuỗi (model vẫn cần đọc prompt làm ngữ cảnh), nhưng đánh dấu các vị trí prompt là "không chấm". Quy ước trong PyTorch và Hugging Face là đặt nhãn của vị trí đó bằng -100 (ignore index). TRL ghi rõ nó dùng ignore index -100 để bỏ token đệm khỏi loss, và cột `labels` của dữ liệu đã tokenize cũng dùng -100 cho token không tính loss. Cross-entropy bỏ các vị trí này và chia cho số token còn lại. Gradient tại đó bằng 0, nên prompt không đẩy trọng số đi đâu.

**Ví dụ số tính tay** (tiếp ví dụ mục 1: xác suất token đúng là 0,2 và 0,1 ở hai vị trí prompt, 0,05 và 0,5 ở hai vị trí response):

1. Không che: (1,609 + 2,303 + 2,996 + 0,693) / 4 = 7,601 / 4 = 1,900.
2. Che prompt: nhãn thành \[-100, -100, Tokyo, \<eos>\], loss = (2,996 + 0,693) / 2 = 3,689 / 2 = 1,844. Chia cho 2, không chia cho 4.
3. Prompt 200 token, response 20 token: khi không che, response chỉ chiếm 20 / 220 = 9,1% trọng số của loss. Che prompt thì là 100%.

**Công thức** (m\_t = 0 nếu nhãn tại t là -100, ngược lại 1):

```latex
\mathcal{L} = -\frac{\sum_t m_t \log p_\theta(y_t \mid x_{\le t})}{\sum_t m_t}, \qquad \frac{\partial \mathcal{L}}{\partial z_t} = \frac{m_t\,(p_t - e_{y_t})}{\sum_s m_s}
```

Ở đây z\_t là logits tại vị trí t, p\_t = softmax(z\_t), e\_y là vector one-hot. Đây là gradient p − y của tuần 10, nhân thêm m\_t.

**Code** (numpy, đựng logits sao cho softmax ra đúng xác suất ở ví dụ trên):

```python
# s3_mask.py — che loss phần prompt bằng nhãn -100 (ignore_index)
import numpy as np
IGNORE = -100

def ce_ignore(logits, labels):
    """cross-entropy trung bình, bỏ các vị trí labels == -100; trả về loss và gradient theo logits"""
    z = logits - logits.max(-1, keepdims=True)
    p = np.exp(z) / np.exp(z).sum(-1, keepdims=True)
    keep = labels != IGNORE
    y = np.where(keep, labels, 0)                       # chỉ số giả cho chỗ bị che, không dùng tới
    nll = -np.log(p[np.arange(len(y)), y])
    loss = nll[keep].sum() / keep.sum()                 # chia cho số token ĐƯỢC tính, không phải T
    g = p.copy(); g[np.arange(len(y)), y] -= 1
    g[~keep] = 0; g /= keep.sum()
    return loss, g

# (a) ví dụ tính tay: 4 vị trí, xác suất của token đúng = 0.2, 0.1 (prompt) | 0.05, 0.5 (response)
probs_true = np.array([0.2, 0.1, 0.05, 0.5])
V = 7
logits = np.full((4, V), np.log(1e-3))
target = np.array([3, 1, 5, 6])                        # thu_do_Nhat?, <asst>, Tokyo, <eos>
for t in range(4):                                     # dựng logits để softmax cho đúng xác suất trên
    rest = (1 - probs_true[t]) / (V - 1)
    logits[t] = np.log(rest); logits[t, target[t]] = np.log(probs_true[t])
full, _ = ce_ignore(logits, target)
masked_labels = target.copy(); masked_labels[:2] = IGNORE
masked, g = ce_ignore(logits, masked_labels)
print(f"khong che : loss = {full:.3f}")
print(f"che prompt: loss = {masked:.3f}")
print("|grad| moi vi tri khi che:", np.abs(g).sum(-1).round(3))

# (b) prompt dài, response ngắn: response chiếm bao nhiêu phần của loss khi KHÔNG che?
for P, R in [(10, 20), (200, 20), (1000, 50)]:
    print(f"prompt {P:4d} tok, response {R:3d} tok: response chiem {R/(P+R):5.1%} trong so loss khi khong che")
```

Kết quả thật:

```bash
khong che : loss = 1.900
che prompt: loss = 1.844
|grad| moi vi tri khi che: [0.   0.   0.95 0.5 ]
prompt   10 tok, response  20 tok: response chiem 66.7% trong so loss khi khong che
prompt  200 tok, response  20 tok: response chiem  9.1% trong so loss khi khong che
prompt 1000 tok, response  50 tok: response chiem  4.8% trong so loss khi khong che
```

Gradient ở hai vị trí prompt bằng đúng 0. Ở vị trí response, tổng |p − e\_y| = 2(1 − p\_đúng), chia cho 2 token được tính: 0,95 và 0,5.

**Liên hệ LLM:** mặc định của hai công cụ khác nhau, nên phải kiểm trước khi train.

- [mlx\_lm.lora](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md): mặc định tính loss mọi token. Thêm `--mask-prompt` để chỉ tính trên completion; chỉ hỗ trợ khuôn `chat` và `completions`.
- [TRL SFTTrainer](https://huggingface.co/docs/trl/main/en/sft_trainer) có hai tùy chọn trong `SFTConfig`. `completion_only_loss` mặc định `None`: với dữ liệu prompt-completion thì chỉ tính trên completion, với dữ liệu language modeling thì tính cả chuỗi. `assistant_only_loss` mặc định `False`: đặt `True` để chỉ tính trên các lượt assistant; cần dữ liệu hội thoại và chat template có `{% generation %}` … `{% endgeneration %}`. Docs nói TRL tự vá template cho một số họ đã biết (ví dụ Qwen3); model khác phải tự kiểm template.
- Hệ quả: file `messages` đưa vào TRL mà không bật `assistant_only_loss` thì loss tính trên cả chuỗi, kể cả lượt user. Muốn che mà template không có `{% generation %}`, đổi dữ liệu sang khuôn prompt-completion.

### 4. Full fine-tune tốn bao nhiêu: 16 byte mỗi tham số

**Vì sao cần:** cách thẳng nhất là train lại toàn bộ trọng số (full fine-tune). Trước khi thử, tính xem máy có chứa nổi không, đúng như cách tuần 11 đã làm.

**Trực giác:** tuần 11 (Bài giảng 2) chia bộ nhớ train làm hai loại. Loại cố định chỉ phụ thuộc N: trọng số 4 byte + gradient 4 byte + m và v của AdamW 8 byte = 16 byte mỗi tham số, đều FP32. Loại thay đổi là activation, phụ thuộc batch và độ dài chuỗi. Grad accumulation và checkpointing chỉ giảm loại thứ hai; chúng không đụng tới 16 byte cố định. Nên nếu riêng 16N đã vượt VRAM thì không mẹo activation nào cứu được.

**Ví dụ số tính tay** (Qwen2.5-1.5B, N ≈ 1,544 tỷ tham số, đếm ở code dưới):

1. Trọng số FP32: 4 × 1,544 × 10⁹ = 6,2 GB.
2. Cộng gradient: 8 × 1,544 × 10⁹ = 12,3 GB.
3. Cộng m, v của AdamW: 16 × 1,544 × 10⁹ = 24,7 GB = 23,0 GiB. Ngưỡng dùng được của card 8 GB là khoảng 7,0 GiB (tuần 11), nên thiếu 3,3 lần, chưa tính activation.

**Công thức:**

```latex
M_{\text{cố định}} = \underbrace{4N}_{\text{trọng số}} + \underbrace{4N}_{\text{gradient}} + \underbrace{8N}_{m,\,v} = 16N \text{ byte}
```

**Code** (python thuần). Cấu hình lấy từ [config.json của Qwen2.5-Coder-1.5B](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B/blob/94fddf431e34febf6c1e297d26d30c95c4f43262/config.json): hidden 1536, intermediate 8960, 28 lớp, 12 head, 2 KV head, vocab 151936, tie\_word\_embeddings = true. Trang config.json của Qwen2.5-1.5B bản gốc không mở được lúc soạn bài. Để kiểm, so số đếm với kích thước file `model.safetensors` của [Qwen2.5-1.5B](https://huggingface.co/Qwen/Qwen2.5-1.5B/tree/main) là 3,09 GB ở bf16. Cách đếm theo tuần 12, mục 1, thêm giả định q, k, v có bias còn o và MLP thì không. Bias chỉ có 28 × (1536 + 2 × 256) ≈ 57 nghìn tham số, nên có hay không cũng không đổi kết luận.

```python
# s4_fullft.py — full fine-tune Qwen2.5-1.5B cần bao nhiêu bộ nhớ?
def n_params(d, ff, L, H, G, V, tied=True):
    hd = d // H
    attn = d*d + d + 2*(d*G*hd + G*hd) + d*d       # q (có bias), k, v (có bias), o (không bias)
    mlp = 3 * d * ff                               # gate, up, down
    per_layer = attn + mlp + 2*d                   # + 2 RMSNorm
    emb = V * d
    return L*per_layer + emb + d + (0 if tied else emb)   # + norm cuối; lm_head dùng chung với embedding

N = n_params(d=1536, ff=8960, L=28, H=12, G=2, V=151936)
print(f"N = {N:,} tham so = {N/1e9:.3f} ty")
print(f"bf16 chi trong so: {2*N/1e9:.2f} GB (file model.safetensors tren Hub: 3.09 GB)")
GiB = 2**30
for name, b in [("trong so fp32", 4), ("+ gradient fp32", 8), ("+ m, v cua AdamW", 16)]:
    print(f"{name:18s}: {b} byte/tham so -> {b*N/1e9:5.1f} GB = {b*N/GiB:5.1f} GiB")
print(f"so voi nguong 7.0 GiB cua card 8 GB: gap {16*N/GiB/7.0:.1f} lan")
```

Kết quả thật:

```bash
N = 1,543,714,304 tham so = 1.544 ty
bf16 chi trong so: 3.09 GB (file model.safetensors tren Hub: 3.09 GB)
trong so fp32     : 4 byte/tham so ->   6.2 GB =   5.8 GiB
+ gradient fp32   : 8 byte/tham so ->  12.3 GB =  11.5 GiB
+ m, v cua AdamW  : 16 byte/tham so ->  24.7 GB =  23.0 GiB
so voi nguong 7.0 GiB cua card 8 GB: gap 3.3 lan
```

Số đếm khớp với file 3,09 GB trên Hub, nên cấu hình trên dùng được cho Qwen2.5-1.5B. Chỉ riêng trọng số FP32 (5,8 GiB) đã gần hết card.

**Liên hệ LLM:** để SFT trên 8 GB chỉ còn một cách: đừng train phần lớn tham số. Nếu đóng băng N tham số gốc thì chúng không cần gradient, m hay v, và có thể giữ ở bf16 (2 byte) hoặc 4 bit. Chỉ một phần nhỏ tham số mới phải trả 16 byte. Đó là LoRA (mục 5) và QLoRA (mục 7).

### 5. LoRA: W + (α/r)·BA

**Vì sao cần:** mục 4 cho thấy phải đóng băng phần lớn tham số. [LoRA](https://arxiv.org/pdf/2106.09685) (Hu và cộng sự, 2021) giữ nguyên W₀ và chỉ học một phần cộng thêm có hạng thấp. Với GPT-3 175B, bài báo báo cáo số tham số cần train ít hơn 10.000 lần và yêu cầu phần cứng giảm 3 lần so với full fine-tune. VRAM khi train giảm từ 1,2 TB xuống 350 GB, checkpoint từ 350 GB còn 35 MB, và không thêm độ trễ lúc chạy.

**Trực giác:** fine-tune là cộng thêm một ma trận ΔW vào W₀. Bài báo cho rằng ΔW có "hạng nội tại" rất thấp: việc mới chỉ cần chỉnh vài hướng, không cần cả ma trận. Nên viết ΔW = BA, với B cỡ d × r và A cỡ r × k, r nhỏ (4, 8, 16). Ba chi tiết quan trọng:

- **A ngẫu nhiên (Gaussian), B = 0.** Lúc bắt đầu BA = 0, nên model giống hệt model gốc; train chỉ đẩy nó đi từ đó. PEFT mặc định cũng đặt B bằng 0 (`init_lora_weights=True`), và [docs](https://huggingface.co/docs/peft/v0.17.0/en/package_reference/lora) ghi là khi chưa train, adapter không làm gì.
- **Nhân với α/r.** Bài báo nhân ΔWx với α/r, α là hằng số, và viết họ "đặt α bằng giá trị r đầu tiên thử và không tinh chỉnh nó". Nhờ vậy khi đổi r, không phải chỉnh lại learning rate nhiều. PEFT mặc định r = 8, `lora_alpha` = 8 (hệ số 1). Tùy chọn `use_rslora=True` đổi hệ số thành α/√r.
- **Merge được.** Train xong, tính W = W₀ + (α/r)BA một lần rồi chạy như model thường. Muốn đổi việc, trừ BA đi rồi cộng B′A′ khác.

**Ví dụ số tính tay** (W₀ = I cỡ 2 × 2, r = 1, α = 2 nên α/r = 2, A = \[1, 2\], x = (1, 1)):

1. Lúc đầu B = (0, 0)ᵀ: Ax = 1 + 2 = 3, B·3 = (0, 0), nên h = W₀x = (1, 1). Giống model gốc.
2. Sau khi train, giả sử B = (0,5; 0)ᵀ. Đường LoRA: 2 × B × 3 = (3, 0), nên h = (1, 1) + (3, 0) = (4, 1).
3. Merge: (α/r)BA = 2 × \[\[0,5 × 1, 0,5 × 2\], \[0, 0\]\] = \[\[1, 2\], \[0, 0\]\], W = \[\[2, 2\], \[0, 1\]\], Wx = (2 + 2, 0 + 1) = (4, 1). Cùng kết quả.
4. Đếm tham số: ma trận 4096 × 4096 có 16.777.216 số; LoRA r = 8 chỉ có 8 × (4096 + 4096) = 65.536, ít hơn 256 lần.

**Công thức** (phương trình 3 của bài báo, thêm hệ số α/r):

```latex
h = W_0 x + \frac{\alpha}{r} B A x, \qquad W_0 \in \mathbb{R}^{d\times k},\; B \in \mathbb{R}^{d\times r},\; A \in \mathbb{R}^{r\times k},\; B_{\text{đầu}} = 0
```

```latex
N_{\text{LoRA}} = r\,(d + k) \quad\text{so với}\quad d\,k
```

**Code** (numpy; "việc mới" là một ΔW thật có hạng 2, train A và B bằng gradient descent trên MSE, W₀ đứng yên):

```python
# s5_lora.py — LoRA: h = W0 x + (alpha/r) B A x, B khởi tạo 0, train xong merge vào W
import numpy as np
rng = np.random.default_rng(0)
d_out, d_in, r, alpha = 64, 64, 4, 8
s = alpha / r

W0 = rng.normal(0, 0.1, (d_out, d_in))                 # trọng số pretrained, ĐÓNG BĂNG
dW_true = rng.normal(0, 0.1, (d_out, 2)) @ rng.normal(0, 0.1, (2, d_in))   # "việc mới" có hạng 2
X = rng.normal(0, 1, (d_in, 512))
Y = (W0 + dW_true) @ X                                 # đầu ra mong muốn sau fine-tune

A = rng.normal(0, 1 / np.sqrt(d_in), (r, d_in))        # A ngẫu nhiên
B = np.zeros((d_out, r))                               # B = 0  ->  BA = 0 lúc đầu

def forward(X): return W0 @ X + s * (B @ (A @ X))

print("buoc 0: |forward - W0 x| =", np.abs(forward(X) - W0 @ X).max())   # đúng bằng model gốc

lr = 0.05
for it in range(1, 3001):
    E = forward(X) - Y                                 # sai số, loss = mean(E^2)/2
    gB = s * E @ (A @ X).T / X.shape[1]
    gA = s * B.T @ E @ X.T / X.shape[1]
    B -= lr * gB; A -= lr * gA                         # chỉ cập nhật A, B; W0 không đổi
    if it in (1, 300, 3000):
        print(f"buoc {it:4d}: loss = {0.5*np.mean(E**2):.6f}")

W_merged = W0 + s * B @ A                              # merge: một ma trận như cũ, không thêm độ trễ
print("sai khac sau merge:", np.abs(W_merged @ X - forward(X)).max())
print("sai so dW hoc duoc so voi dW that:", np.linalg.norm(s*B@A - dW_true) / np.linalg.norm(dW_true))
print(f"tham so train: full = {d_out*d_in}, LoRA r={r}: {r*(d_in+d_out)}")
for d in (896, 1536, 4096):
    print(f"ma tran {d}x{d}, r=8: full {d*d:,} vs LoRA {8*2*d:,} (it hon {d*d/(16*d):.0f} lan)")
```

Kết quả thật:

```bash
buoc 0: |forward - W0 x| = 0.0
buoc    1: loss = 0.006902
buoc  300: loss = 0.000035
buoc 3000: loss = 0.000000
sai khac sau merge: 3.1086244689504383e-15
sai so dW hoc duoc so voi dW that: 3.1569358741951146e-12
tham so train: full = 4096, LoRA r=4: 512
ma tran 896x896, r=8: full 802,816 vs LoRA 14,336 (it hon 56 lan)
ma tran 1536x1536, r=8: full 2,359,296 vs LoRA 24,576 (it hon 96 lan)
ma tran 4096x4096, r=8: full 16,777,216 vs LoRA 65,536 (it hon 256 lan)
```

Đọc kết quả: ở bước 0 output trùng model gốc tới từng bit (0.0), vì B = 0. ΔW thật có hạng 2 nên r = 4 đủ học đúng nó (sai số 3·10⁻¹²). Merge vào W cho cùng output, chỉ lệch 10⁻¹⁵ do làm tròn số thực. Nếu ΔW thật có hạng lớn hơn r, LoRA chỉ học được xấp xỉ tốt nhất có hạng r.

**Liên hệ LLM:** Bảng 6 của bài LoRA (GPT-3) cho thấy r = 1 đã đủ khi áp cho cả W\_q và W\_v: WikiSQL 73,4% ở r = 1 so với 73,5% ở r = 64. Nên r nhỏ thường không phải nút thắt. File adapter bạn nhận sau Lab 10 chỉ chứa A và B, nên nhỏ hơn model nhiều lần. Muốn chạy bằng Ollama hay llama.cpp thì merge vào W trước rồi mới chuyển định dạng (Bài giảng 1).

### 6. Target modules: gắn LoRA vào ma trận nào

**Vì sao cần:** mỗi lớp Transformer có bảy ma trận tuyến tính, và bạn phải chọn gắn LoRA vào đâu (`target_modules`). Chọn ít thì rẻ nhưng có thể học kém; chọn hết thì số tham số và bộ nhớ tăng.

**Trực giác:** trong bản Hugging Face của Qwen2, bảy ma trận mang tên `q_proj`, `k_proj`, `v_proj`, `o_proj` (attention, tuần 12 mục 5) và `gate_proj`, `up_proj`, `down_proj` (SwiGLU, tuần 12 mục 3). LoRA của một ma trận d\_in → d\_out tốn r(d\_in + d\_out) tham số, nên ma trận càng "rộng" càng tốn. Vì GQA chỉ có 2 KV head, `k_proj` và `v_proj` hẹp (ra 128 hoặc 256 chiều). Ngược lại, ba ma trận MLP rất rộng vì ff gần gấp 6 lần d. Hai bài báo cho hai kết quả khác nhau:

- [LoRA](https://arxiv.org/pdf/2106.09685) chỉ gắn vào W\_q và W\_v. Với cùng ngân sách 18 triệu tham số trên GPT-3, cặp (W\_q, W\_v) với r = 4 cho 73,7% WikiSQL, cao hơn chỉ W\_q với r = 8 (70,4%).
- [QLoRA](https://arxiv.org/pdf/2305.14314) thấy phải gắn LoRA vào mọi lớp tuyến tính của khối Transformer mới theo kịp full fine-tune; chỉ gắn vào query và value thì không đạt.

PEFT có sẵn giá trị `target_modules="all-linear"`: chọn mọi lớp linear, trừ lớp output. Nếu để `None`, PEFT chọn theo kiến trúc và báo lỗi nếu không biết kiến trúc đó ([docs PEFT](https://huggingface.co/docs/peft/v0.17.0/en/package_reference/lora)).

**Ví dụ số tính tay** (Qwen2.5-1.5B: d = 1536, ff = 8960, 28 lớp, k/v ra 2 × 128 = 256 chiều; r = 8):

1. `q_proj` 1536 → 1536: 8 × (1536 + 1536) = 24.576. `o_proj` cũng vậy.
2. `k_proj` 1536 → 256: 8 × (1536 + 256) = 14.336. `v_proj` cũng vậy.
3. Mỗi ma trận MLP: 8 × (1536 + 8960) = 83.968.
4. Một lớp, cả bảy: 2 × 24.576 + 2 × 14.336 + 3 × 83.968 = 329.728. Nhân 28 lớp: 9.232.384 tham số, tức 0,60% model. Riêng q, v: 28 × (24.576 + 14.336) = 1.089.536 (0,07%).

**Công thức** (T là tập target modules):

```latex
N_{\text{LoRA}} = L \cdot r \sum_{m \in T} \left(d^{(m)}_{\text{in}} + d^{(m)}_{\text{out}}\right)
```

**Code** (python thuần). Cấu hình 0.5B lấy từ [config.json của Qwen2.5-0.5B](https://huggingface.co/Qwen/Qwen2.5-0.5B/raw/main/config.json): hidden 896, intermediate 4864, 24 lớp, 14 head, 2 KV head, vocab 151936, tie\_word\_embeddings = true. Cấu hình 1.5B như mục 4.

```python
# s6_targets.py — số tham số LoRA theo r và theo target modules, cho Qwen2.5-0.5B và 1.5B
def shapes(d, ff, H, G):
    hd = d // H
    return {"q_proj": (d, d), "k_proj": (d, G*hd), "v_proj": (d, G*hd), "o_proj": (d, d),
            "gate_proj": (d, ff), "up_proj": (d, ff), "down_proj": (ff, d)}    # (d_in, d_out)

def n_params(d, ff, L, H, G, V=151936):               # như s4_fullft.py, embedding dùng chung
    hd = d // H
    return L * (2*d*d + d + 2*(d*G*hd + G*hd) + 3*d*ff + 2*d) + V*d + d

models = {"Qwen2.5-0.5B": dict(d=896, ff=4864, L=24, H=14, G=2),
          "Qwen2.5-1.5B": dict(d=1536, ff=8960, L=28, H=12, G=2)}
for c in models.values(): c["N"] = n_params(c["d"], c["ff"], c["L"], c["H"], c["G"])
targets = {"q,v": ["q_proj", "v_proj"],
           "q,k,v,o": ["q_proj", "k_proj", "v_proj", "o_proj"],
           "all-linear (7)": ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]}
for name, c in models.items():
    sh = shapes(c["d"], c["ff"], c["H"], c["G"])
    print(f"== {name}: N={c['N']:,}, L={c['L']}, d={c['d']}, ff={c['ff']}, kv dim={sh['k_proj'][1]}")
    for m, (i, o) in sh.items():
        print(f"   {m:9s} {i:5d} -> {o:5d}: r=8 them {8*(i+o):6,} tham so/lop")
    for tname, ms in targets.items():
        for r in (8, 16, 64):
            n = c["L"] * sum(r * sum(sh[m]) for m in ms)
            print(f"   {tname:15s} r={r:2d}: {n:>11,} tham so = {100*n/c['N']:5.2f}% model")
```

Kết quả thật:

```bash
== Qwen2.5-0.5B: N=494,032,768, L=24, d=896, ff=4864, kv dim=128
   q_proj      896 ->   896: r=8 them 14,336 tham so/lop
   k_proj      896 ->   128: r=8 them  8,192 tham so/lop
   v_proj      896 ->   128: r=8 them  8,192 tham so/lop
   o_proj      896 ->   896: r=8 them 14,336 tham so/lop
   gate_proj   896 ->  4864: r=8 them 46,080 tham so/lop
   up_proj     896 ->  4864: r=8 them 46,080 tham so/lop
   down_proj  4864 ->   896: r=8 them 46,080 tham so/lop
   q,v             r= 8:     540,672 tham so =  0.11% model
   q,v             r=16:   1,081,344 tham so =  0.22% model
   q,v             r=64:   4,325,376 tham so =  0.88% model
   q,k,v,o         r= 8:   1,081,344 tham so =  0.22% model
   q,k,v,o         r=16:   2,162,688 tham so =  0.44% model
   q,k,v,o         r=64:   8,650,752 tham so =  1.75% model
   all-linear (7)  r= 8:   4,399,104 tham so =  0.89% model
   all-linear (7)  r=16:   8,798,208 tham so =  1.78% model
   all-linear (7)  r=64:  35,192,832 tham so =  7.12% model
== Qwen2.5-1.5B: N=1,543,714,304, L=28, d=1536, ff=8960, kv dim=256
   q_proj     1536 ->  1536: r=8 them 24,576 tham so/lop
   k_proj     1536 ->   256: r=8 them 14,336 tham so/lop
   v_proj     1536 ->   256: r=8 them 14,336 tham so/lop
   o_proj     1536 ->  1536: r=8 them 24,576 tham so/lop
   gate_proj  1536 ->  8960: r=8 them 83,968 tham so/lop
   up_proj    1536 ->  8960: r=8 them 83,968 tham so/lop
   down_proj  8960 ->  1536: r=8 them 83,968 tham so/lop
   q,v             r= 8:   1,089,536 tham so =  0.07% model
   q,v             r=16:   2,179,072 tham so =  0.14% model
   q,v             r=64:   8,716,288 tham so =  0.56% model
   q,k,v,o         r= 8:   2,179,072 tham so =  0.14% model
   q,k,v,o         r=16:   4,358,144 tham so =  0.28% model
   q,k,v,o         r=64:  17,432,576 tham so =  1.13% model
   all-linear (7)  r= 8:   9,232,384 tham so =  0.60% model
   all-linear (7)  r=16:  18,464,768 tham so =  1.20% model
   all-linear (7)  r=64:  73,859,072 tham so =  4.78% model
```

Ba ma trận MLP chiếm 251.904 / 329.728 = 76% tham số LoRA mỗi lớp, nên bật all-linear tốn khoảng 8 lần so với chỉ q, v. Nhân đôi r thì nhân đôi số tham số.

**Liên hệ LLM:** ngay cả trường hợp đắt nhất trong bảng (1.5B, all-linear, r = 64: 73,9 triệu tham số), phần 16 byte chỉ là 16 × 73,9 × 10⁶ = 1,18 GB. Với r = 8 là 16 × 9,23 × 10⁶ = 0,15 GB. Model gốc đóng băng ở bf16 còn 2 byte mỗi tham số, tức 3,09 GB. Tổng phần cố định là 3,24 GB với r = 8 và 4,27 GB với r = 64, chưa tính activation, so với 24,7 GB của full fine-tune. Activation vẫn phải tính qua cả model, nên grad checkpointing của tuần 11 vẫn có ích.

### 7. QLoRA: model gốc 4 bit NF4, adapter vẫn 16 bit

**Vì sao cần:** với LoRA, phần lớn nhất còn lại là model gốc ở bf16 (2 byte mỗi tham số). Model 7B cần khoảng 13 GiB chỉ cho phần đó, không vừa 8 GB. [QLoRA](https://arxiv.org/pdf/2305.14314) (Dettmers và cộng sự, 2023) lưu model gốc ở 4 bit và train LoRA trên đó. Bài báo fine-tune được model 65B trên một GPU 48 GB, giảm bộ nhớ từ hơn 780 GB xuống dưới 48 GB. Model Guanaco của họ đạt 99,3% mức của ChatGPT trên bộ Vicuna sau khoảng 24 giờ train trên một GPU.

**Trực giác:** ba ý, đều nối với tuần 11 và 12.

- **NF4 (NormalFloat 4 bit).** Tuần 12 dùng các mức cách đều nhau (int4 absmax: 15 mức từ −7 tới 7). Nhưng trọng số gần với phân phối chuẩn: dày ở giữa, thưa ở hai đuôi. NF4 đặt 16 mức theo phân vị của N(0, 1), nên mỗi mức giữ khoảng cùng số trọng số, rồi chuẩn hóa về \[−1, 1\]. Bài báo dùng 8 mức cho nửa dương và 7 mức cho nửa âm, cộng số 0, để có số 0 đúng tuyệt đối. Giống tuần 12, trọng số được chia khối 64 số, mỗi khối có một hằng số absmax.
- **Double quantization.** Hằng số của mỗi khối là một số 32 bit cho 64 trọng số, tức thêm 32 / 64 = 0,5 bit mỗi tham số (tuần 12 tính 0,5 bit với nhóm 32 và scale fp16, cùng một con số). QLoRA lượng tử hóa luôn các hằng số đó xuống số thực 8 bit, theo khối 256, còn 8/64 + 32/(64 · 256) ≈ 0,127 bit, tiết kiệm 0,373 bit mỗi tham số.
- **Paged optimizer.** Dùng unified memory của NVIDIA: khi GPU hết bộ nhớ, trạng thái optimizer tự được chuyển sang RAM CPU và đưa lại GPU khi cần cập nhật. Nó chống các đỉnh bộ nhớ đột ngột, không làm phần cố định nhỏ đi.

Lúc tính, trọng số 4 bit được giải lượng tử về bf16; gradient chạy qua W₀ để tới A, B, nhưng W₀ không được cập nhật. Docs Transformers về [bitsandbytes](https://huggingface.co/docs/transformers/quantization/bitsandbytes) ghi: nên dùng NF4 khi train model gốc 4 bit, và train 4/8 bit chỉ hỗ trợ train tham số thêm vào như LoRA adapter.

**Ví dụ số tính tay:**

1. Bit mỗi tham số không có double quantization: 4 + 32/64 = 4,5. Có double quantization: 4 + 8/64 + 32/16384 = 4 + 0,125 + 0,002 = 4,127.
2. Qwen2.5-1.5B: 1,544 × 10⁹ × 4,127 / 8 = 0,80 × 10⁹ byte = 0,74 GiB, so với 2,88 GiB ở bf16.
3. Model 7B (số tròn): 7 × 10⁹ × 4,127 / 8 = 3,61 × 10⁹ byte = 3,36 GiB, so với 13,04 GiB ở bf16. Chỉ có bản 4 bit còn chỗ cho activation trong ngưỡng 7,0 GiB.
4. Một khối: absmax = 0,05, trọng số w = 0,012. Chia ra 0,24; mức NF4 gần nhất là 0,2461. Giải lượng tử: 0,2461 × 0,05 = 0,01231, sai 0,0003.

**Công thức** (phương trình 4 của bài báo, Q\_X là hàm phân vị của N(0, 1), k = 4; và số bit mỗi tham số):

```latex
q_i = \frac{1}{2}\left( Q_X\!\left(\frac{i}{2^k+1}\right) + Q_X\!\left(\frac{i+1}{2^k+1}\right) \right)
```

```latex
b_{\text{QLoRA}} = 4 + \frac{8}{64} + \frac{32}{64 \cdot 256} \approx 4{,}127 \text{ bit}, \qquad M \approx \frac{b}{8} N + 16\, N_{\text{LoRA}} \text{ byte}
```

**Code** (numpy + scipy cho hàm phân vị `norm.ppf`). Lưu ý trung thực: áp nguyên phương trình 4 với i = 0…15 cho mức đầu tiên là −∞ (vì Q\_X(0) = −∞), và bài báo không ghi cách cắt hai đầu. Cách dựng dưới đây (8 phân vị dương, 7 phân vị âm, lấy đều xác suất từ 0,5 tới một "offset") là bài giảng tự tìm. Offset = ½(31/32 + 29/30) cũng do thử mà ra. Nó khớp 16 số ở Appendix E của bài báo tới 2 × 10⁻⁷, mức làm tròn của float32. Vì vậy hãy coi đây là một cách tái tạo ra đúng các số, không phải công thức chính thức; phần (b) dùng thẳng 16 số của bài báo.

```python
# s7_nf4.py — dựng 16 mức NF4, so với int4 đều nhau, rồi tính bộ nhớ QLoRA
import numpy as np
from scipy.stats import norm

# (a) 16 mức NF4: 8 mức dương + số 0 + 7 mức âm, lấy theo phân vị của N(0, 1) rồi chuẩn hóa về [-1, 1]
#     offset là giá trị bài giảng TỰ TÌM để khớp Appendix E (bài báo không ghi số này)
offset = 0.5 * (31/32 + 29/30)                           # = 0.96770833...
pos = norm.ppf(np.linspace(offset, 0.5, 9)[:-1])       # 8 phân vị dương
neg = -norm.ppf(np.linspace(offset, 0.5, 8)[:-1])      # 7 phân vị âm
nf4 = np.sort(np.concatenate([pos, [0.0], neg])); nf4 /= np.abs(nf4).max()
paper = np.array([-1.0, -0.6961928009986877, -0.5250730514526367, -0.39491748809814453,
    -0.28444138169288635, -0.18477343022823334, -0.09105003625154495, 0.0, 0.07958029955625534,
    0.16093020141124725, 0.24611230194568634, 0.33791524171829224, 0.44070982933044434,
    0.5626170039176941, 0.7229568362236023, 1.0])      # Appendix E của bài QLoRA
np.set_printoptions(precision=4, suppress=True)
print("NF4 dung lai:", nf4)
print("lech lon nhat so voi bai bao:", np.abs(nf4 - paper).max())

# (b) lượng tử hóa theo khối 64 (absmax như tuần 12), so NF4 với int4 đều nhau
def quant_block(w, levels, g=64):
    wb = w.reshape(-1, g)
    s = np.abs(wb).max(1, keepdims=True)               # 1 hằng số absmax cho mỗi khối 64
    idx = np.abs(wb[:, :, None] / s[:, :, None] - levels).argmin(-1)   # mức gần nhất, lưu 4 bit
    return (levels[idx] * s).reshape(w.shape)
int4 = np.arange(-7, 8) / 7                            # 15 mức đều, đối xứng (absmax int4 tuần 12)
rng = np.random.default_rng(0)
W = rng.normal(0, 0.02, 1024 * 1024)                   # trọng số gần phân phối chuẩn
for name, lv in [("int4 deu  ", int4), ("NF4       ", paper)]:
    Wq = quant_block(W, lv)
    print(f"{name}: sai so tuong doi {np.linalg.norm(Wq - W) / np.linalg.norm(W):.2%}")

# (c) bit mỗi tham số: hằng số khối 64 ở fp32, rồi double quantization (fp8, khối 256)
plain = 4 + 32 / 64
dq = 4 + 8 / 64 + 32 / (64 * 256)
print(f"bit/tham so: khong DQ {plain:.3f}, co DQ {dq:.3f} (tiet kiem {plain - dq:.3f})")

# (d) bộ nhớ phần cố định khi QLoRA (chỉ đếm trọng số + adapter; chưa tính activation, CUDA)
GiB = 2**30
for name, N, n_lora in [("Qwen2.5-1.5B", 1_543_714_304, 9_232_384), ("model 7B (so tron)", 7.0e9, None)]:
    if n_lora is None: n_lora = 0.006 * N               # giả định adapter ~0,6% model như 1.5B ở trên
    base_bf16, base_4 = 2 * N, N * dq / 8
    ad = 16 * n_lora
    print(f"{name}: bf16 {base_bf16/GiB:5.2f} GiB | NF4+DQ {base_4/GiB:5.2f} GiB | adapter (16 B) {ad/GiB:4.2f} GiB"
          f" | LoRA tong {(base_bf16+ad)/GiB:5.2f} GiB, QLoRA tong {(base_4+ad)/GiB:5.2f} GiB")
```

Kết quả thật:

```bash
NF4 dung lai: [-1.     -0.6962 -0.5251 -0.3949 -0.2844 -0.1848 -0.091   0.      0.0796
  0.1609  0.2461  0.3379  0.4407  0.5626  0.723   1.    ]
lech lon nhat so voi bai bao: 1.9206412893435498e-07
int4 deu  : sai so tuong doi 10.77%
NF4       : sai so tuong doi 9.19%
bit/tham so: khong DQ 4.500, co DQ 4.127 (tiet kiem 0.373)
Qwen2.5-1.5B: bf16  2.88 GiB | NF4+DQ  0.74 GiB | adapter (16 B) 0.14 GiB | LoRA tong  3.01 GiB, QLoRA tong  0.88 GiB
model 7B (so tron): bf16 13.04 GiB | NF4+DQ  3.36 GiB | adapter (16 B) 0.63 GiB | LoRA tong 13.66 GiB, QLoRA tong  3.99 GiB
```

Trên trọng số có phân phối chuẩn, NF4 sai 9,2% so với 10,8% của int4 đều. So sánh này hơi thiên về NF4, vì int4 đối xứng chỉ dùng 15 mức còn NF4 dùng đủ 16. Phần 7B dùng hai giả định: N = 7,0 tỷ và adapter bằng 0,6% model.

**Liên hệ LLM:** đây là ước lượng chặn dưới. Bài QLoRA đo được 5.048 MB cho riêng model gốc 4 bit của LLaMA 7B, cao hơn khá nhiều so với phép tính trên. Bài báo cũng đo activation của model 7B với batch 1: gradient đầu vào của LoRA 567 MB, còn khoảng 18 MB mỗi chuỗi khi bật gradient checkpointing; tham số LoRA 26 MB. Vậy trên 8 GB: model 1.5B chạy LoRA bf16 được, QLoRA thì còn rộng; model 7B chỉ có thể chạy QLoRA, kèm checkpointing và batch nhỏ với grad accumulation (tuần 11). Trong code TRL + PEFT, bật QLoRA bằng `BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=torch.bfloat16)`. Docs Transformers ghi double quantization tiết kiệm thêm khoảng 0,4 bit mỗi tham số, khớp với con số 0,373. Với mlx\_lm.lora, chỉ cần trỏ `--model` tới một model đã lượng tử hóa (tạo bằng `convert` với cờ `-q`) là nó tự chạy QLoRA.

### 8. Chọn siêu tham số: lr, r, α, số bước, số mẫu

**Vì sao cần:** LoRA có thêm ba nút (r, α, target modules) bên cạnh lr, batch và số bước. Sai lr là lỗi đắt nhất: dùng lr mặc định của full fine-tune (2e-5) cho LoRA thì thấp hơn khoảng 5 lần so với mức TRL khuyên, nên model học chậm, còn train quá nhiều vòng trên tập nhỏ thì model học thuộc lòng.

**Trực giác:** A và B bắt đầu từ gần 0 và chỉ có vài triệu số, nên cần bước lớn hơn để đi được xa. TRL nói rõ lý do: khi dùng LoRA, chỉ các tham số mới được học. α/r là một hệ số nhân vào đường LoRA, nên nó tác động giống một phần của lr; đổi α mà không chỉnh lr là đổi tốc độ học. Bảng dưới chỉ gồm các số có nguồn:

| Siêu tham số | Giá trị | Nguồn |
| --- | --- | --- |
| lr mặc định của SFTConfig (full fine-tune) | 2e-5 | [TRL](https://huggingface.co/docs/trl/main/en/sft_trainer) |
| lr khuyên dùng khi có LoRA | khoảng 1e-4 | [TRL](https://huggingface.co/docs/trl/main/en/sft_trainer) |
| lr LoRA trên GPT-3 175B và GPT-2 | 2e-4 | [LoRA](https://arxiv.org/pdf/2106.09685), Bảng 11–12 |
| lr LoRA trên RoBERTa base / large | 4e-4 – 5e-4 / 2e-4 – 4e-4 | [LoRA](https://arxiv.org/pdf/2106.09685), Bảng 9 |
| α | đặt bằng r đầu tiên thử, không tinh chỉnh | [LoRA](https://arxiv.org/pdf/2106.09685), mục 4.1 |
| QLoRA: lr | 2e-4 (7B, 13B), 1e-4 (33B, 65B) | [QLoRA](https://arxiv.org/pdf/2305.14314), Bảng 9 |
| QLoRA: r, α, nơi gắn | r = 64, α = 16, mọi lớp linear | [QLoRA](https://arxiv.org/pdf/2305.14314), phụ lục B.2 |
| QLoRA: dropout, batch, lịch lr, max grad norm | 0,1 (≤ 13B) / 0,05; batch 16 (7B, 13B); lr hằng số; 0,3 | [QLoRA](https://arxiv.org/pdf/2305.14314), phụ lục B.2 |
| PEFT mặc định | r = 8, lora\_alpha = 8, lora\_dropout = 0 | [PEFT](https://huggingface.co/docs/peft/v0.17.0/en/package_reference/lora) |
| mlx\_lm.lora mặc định | `--num-layers` 16, `--batch-size` 4; ví dụ trong docs dùng `--iters 600` | [mlx-lm LORA.md](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md) |

Hai kết luận có nguồn về r và dữ liệu. Bài QLoRA thấy r không ảnh hưởng rõ tới kết quả, và Bảng 6 của bài LoRA cũng vậy (mục 5). Bài QLoRA còn thấy 9.209 mẫu OASST1 cho chatbot tốt hơn 450 nghìn mẫu FLAN v2, và kết luận chất lượng dữ liệu quan trọng hơn số lượng rất nhiều.

Những điều sau là kinh nghiệm phổ biến, không có nguồn trong các trang đã mở, chỉ mang tính gợi ý: vài trăm tới vài nghìn mẫu sạch thường đủ để dạy một định dạng hoặc giọng văn; 1–3 epoch trên tập nhỏ; r trong khoảng 8–64 với α bằng r hoặc 2r; bắt đầu từ lr 1e-4 đến 2e-4 rồi chỉnh theo validation loss.

**Ví dụ số tính tay:**

1. Hệ số α/r: PEFT mặc định 8/8 = 1; QLoRA 16/64 = 0,25; bài LoRA (α = r) là 1. Nếu giữ α = 16 mà tăng r từ 16 lên 64, hệ số giảm từ 1 xuống 0,25.
2. Số bước: 1000 mẫu, batch 4, grad accumulation 4, tức batch hiệu dụng 16 (tuần 11). Một epoch là 1000 / 16 = 62,5, làm tròn lên 63 bước; 3 epoch là 189 bước.
3. Ngược lại, mlx\_lm với `--iters 600` và `--batch-size 4` duyệt 2400 mẫu, tức 2,4 epoch trên tập 1000 mẫu. Với tập 100 mẫu thì là 24 epoch, đủ để học thuộc lòng.

**Công thức:**

```latex
\text{số bước} = E \cdot \left\lceil \frac{N_{\text{mẫu}}}{B \cdot K} \right\rceil, \qquad \text{epoch} = \frac{\text{iters} \cdot B}{N_{\text{mẫu}}}, \qquad h = W_0 x + \frac{\alpha}{r} BAx
```

(B là batch, K là số bước grad accumulation, E là số epoch.)

**Code** (numpy; LoRA r = 16 trên tập train 40 mẫu có nhiễu, tập validation 500 mẫu; loss tối thiểu có thể đạt là mức nhiễu 0,045):

```python
# s8_overfit.py — tập nhỏ + nhiều vòng = overfit; theo dõi validation loss để chọn điểm dừng
import numpy as np
rng = np.random.default_rng(1)
d, r, alpha = 32, 16, 16
s = alpha / r
W0 = rng.normal(0, 0.2, (d, d))
dW = rng.normal(0, 0.5, (d, 2)) @ rng.normal(0, 0.5, (2, d))          # việc mới thật: hạng 2
def data(n):
    X = rng.normal(0, 1, (d, n))
    return X, (W0 + dW) @ X + rng.normal(0, 0.3, (d, n))              # nhãn có nhiễu
Xtr, Ytr = data(40)                                                    # tập train RẤT nhỏ
Xva, Yva = data(500)

def run(n_steps, lr=0.02):
    A = rng.normal(0, 1/np.sqrt(d), (r, d)); B = np.zeros((d, r))
    hist = []
    for t in range(1, n_steps + 1):
        E = W0 @ Xtr + s * B @ (A @ Xtr) - Ytr
        gB = s * E @ (A @ Xtr).T / Xtr.shape[1]; gA = s * B.T @ E @ Xtr.T / Xtr.shape[1]
        B -= lr * gB; A -= lr * gA
        if t in (1, 50, 100, 200, 400, 800, 1600, 3200, 6400):
            Eva = W0 @ Xva + s * B @ (A @ Xva) - Yva
            hist.append((t, 0.5*np.mean(E**2), 0.5*np.mean(Eva**2)))
    return hist
for t, ltr, lva in run(6400):
    print(f"buoc {t:5d}: train {ltr:.4f}   val {lva:.4f}")
print("muc nhieu (loss toi thieu co the dat):", 0.5 * 0.3**2)
```

Kết quả thật:

```bash
buoc     1: train 1.1927   val 1.1594
buoc    50: train 0.0580   val 0.2902
buoc   100: train 0.0349   val 0.1803
buoc   200: train 0.0274   val 0.1237
buoc   400: train 0.0230   val 0.0929
buoc   800: train 0.0198   val 0.0897
buoc  1600: train 0.0169   val 0.1144
buoc  3200: train 0.0151   val 0.1456
buoc  6400: train 0.0140   val 0.1648
muc nhieu (loss toi thieu co the dat): 0.045
```

Train loss giảm mãi và xuống dưới mức nhiễu 0,045: model đang học thuộc cả nhiễu của 40 mẫu. Validation loss thấp nhất quanh bước 800 (0,090) rồi tăng lại, tới bước 6400 là 0,165. Nếu chỉ nhìn train loss thì bạn sẽ chọn checkpoint tệ nhất.

**Liên hệ LLM:** ở Lab 10, luôn tách `valid.jsonl` riêng (mlx\_lm sẽ in validation loss) và lưu adapter theo mốc để chọn điểm dừng. Nếu loss không giảm sau vài chục bước, kiểm lr trước (có đang dùng 2e-5 của full fine-tune không?), rồi kiểm mask (mục 3). Validation loss tăng trong khi train loss vẫn giảm thì giảm số bước hoặc thêm dữ liệu, đừng tăng r.

### 9. Đánh giá: tập chấm 50 câu, giám khảo LLM và việc quên

**Vì sao cần:** validation loss thấp không có nghĩa là câu trả lời tốt hơn. Loss chỉ đo model bắt chước câu trả lời mẫu giỏi đến đâu. Câu hỏi thật là: trên những câu chưa thấy bao giờ, model sau SFT có trả lời đúng hơn model trước SFT không, và nó có hỏng ở việc cũ không.

**Trực giác:** giữ riêng 50 câu không nằm trong tập train, có đáp án hoặc tiêu chí chấm viết sẵn. Chạy cả hai model trên cùng 50 câu, cùng cách sinh (nhiệt độ, độ dài tối đa), rồi chấm đạt/trượt. Bạn có hai cách chấm:

- **Chấm tay:** chậm nhưng đáng tin. Với 50 câu, bạn tự làm được.
- **LLM-as-judge:** cho một model mạnh đọc câu hỏi, tiêu chí và câu trả lời, rồi cho điểm. Bài [QLoRA](https://arxiv.org/pdf/2305.14314) so GPT-4 với người chấm. Ở mức xếp hạng hệ thống, độ đồng thuận là vừa phải: Kendall τ = 0,43, Spearman r = 0,55. Ở mức từng câu thì yếu hơn: Fleiss κ = 0,25 so với đa số người chấm. Bài báo kết luận GPT-4 là lựa chọn rẻ và hợp lý thay người chấm. Nói cách khác: đủ tin để so hai model, chưa đủ tin để phán từng câu. Vì vậy hãy chấm tay một phần và đo độ đồng thuận trước khi tin giám khảo.

Rủi ro thứ hai là **catastrophic forgetting**: train trên việc mới có thể làm model kém đi ở việc cũ. LoRA không sửa W₀ và gỡ adapter ra là về lại model gốc, nhưng khi adapter đang bật thì output vẫn có thể hỏng ở việc cũ. Cách kiểm đơn giản: thêm vào tập chấm vài câu tổng quát ngoài chủ đề, và đếm số câu từ đúng chuyển thành sai, không chỉ nhìn điểm trung bình.

**Ví dụ số tính tay** (số giả lập để minh họa):

1. Trước SFT đúng 21/50 = 42%. Sau SFT, 16 câu từ sai thành đúng và 3 câu từ đúng thành sai: 21 + 16 − 3 = 34/50 = 68%, tăng 26 điểm phần trăm. Ba câu xấu đi phải đọc từng câu.
2. Độ đồng thuận: giám khảo và người cùng ý ở 40/50 câu, p\_o = 0,8. Giám khảo cho đạt 30 câu (0,6), người cho đạt 28 (0,56).
3. Nếu đoán bừa, xác suất trùng là p\_e = 0,6 × 0,56 + 0,4 × 0,44 = 0,336 + 0,176 = 0,512.
4. Cohen κ = (0,8 − 0,512) / (1 − 0,512) = 0,288 / 0,488 = 0,590. Con số 80% cùng ý nghe cao, nhưng sau khi trừ phần trùng do may mắn thì chỉ còn 0,59.

**Công thức:**

```latex
\Delta = \frac{1}{n}\sum_{i=1}^{n}\left(s^{\text{sau}}_i - s^{\text{trước}}_i\right), \qquad \kappa = \frac{p_o - p_e}{1 - p_e}
```

**Code** (numpy; bootstrap theo cặp câu: lấy lại 50 câu có hoàn lại, giữ điểm trước/sau của cùng một câu đi cùng nhau):

```python
# s9_eval.py — chấm 50 câu: so trước/sau, khoảng tin cậy bootstrap, và độ đồng thuận giám khảo LLM với người
import numpy as np
rng = np.random.default_rng(0)
n = 50
# (a) điểm đúng/sai (1/0) của cùng 50 câu, trước và sau SFT (số giả lập để minh họa)
before = np.array([1]*21 + [0]*29)
after = before.copy()
after[21:21+16] = 1            # 16 câu sai -> đúng
after[0:3] = 0                 # 3 câu đúng -> sai (dấu hiệu quên)
print(f"truoc: {before.mean():.0%}  sau: {after.mean():.0%}  chenh: {after.mean()-before.mean():+.0%}")
print("so cau tot len:", int(((after == 1) & (before == 0)).sum()), " xau di:", int(((after == 0) & (before == 1)).sum()))
idx = rng.integers(0, n, (10000, n))                  # bootstrap theo CẶP câu: lấy lại 50 câu có hoàn lại
diff = after[idx].mean(1) - before[idx].mean(1)
lo, hi = np.percentile(diff, [2.5, 97.5])
print(f"khoang tin cay 95% cua chenh lech: [{lo:+.0%}, {hi:+.0%}]")

# (b) giám khảo LLM so với người chấm: Cohen's kappa trên 50 câu
human = np.array([1]*28 + [0]*22)
judge = human.copy()
judge[[0, 1, 2, 3]] = 0        # 4 câu người cho đạt, giám khảo cho trượt
judge[28:34] = 1               # 6 câu người cho trượt, giám khảo cho đạt
p_o = (judge == human).mean()
p_e = judge.mean()*human.mean() + (1-judge.mean())*(1-human.mean())
print(f"giam khao cho dat {judge.sum()}, nguoi cho dat {human.sum()}")
print(f"dong y p_o = {p_o:.3f}, ngau nhien p_e = {p_e:.3f}, kappa = {(p_o-p_e)/(1-p_e):.3f}")
```

Kết quả thật:

```bash
truoc: 42%  sau: 68%  chenh: +26%
so cau tot len: 16  xau di: 3
khoang tin cay 95% cua chenh lech: [+10%, +42%]
giam khao cho dat 30, nguoi cho dat 28
dong y p_o = 0.800, ngau nhien p_e = 0.512, kappa = 0.590
```

Với 50 câu, mức tăng 26 điểm có khoảng tin cậy 95% từ +10 tới +42 điểm. Khoảng này không chứa 0 nên có thể tin là có cải thiện, nhưng độ lớn thật thì chưa chắc. Khoảng này rộng tới 32 điểm, nên một chênh lệch chỉ 4–6 điểm trên 50 câu thường không phân biệt được với nhiễu; chạy lại script với số của bạn để biết.

**Liên hệ LLM:** Lab 10 dùng đúng quy trình này: chấm 50 câu cho model gốc, bản LoRA và bản QLoRA, chấm tay ít nhất một phần để tính κ với giám khảo LLM, và liệt kê các câu từ đúng thành sai. InstructGPT cũng kiểm điều này: bài báo báo cáo model cải thiện mà chỉ giảm ít trên các benchmark NLP chuẩn.

### 10. SFT chỉ là bước đầu

SFT dạy model bắt chước câu trả lời mẫu. Nó không cho model biết trong hai câu trả lời đều đúng khuôn, câu nào tốt hơn. Quy trình [InstructGPT](https://arxiv.org/abs/2203.02155) vì vậy có bước thứ hai: người gán nhãn xếp hạng các output, một reward model học từ thứ hạng đó, rồi model được tối ưu tiếp bằng học tăng cường (RLHF). Bảng các họ model ở Bài giảng 1 cũng ghi OLMo 2 được post-train theo thứ tự SFT, rồi DPO, rồi RLVR. SFT luôn đứng đầu vì các bước sau cần một model đã biết trả lời đúng khuôn hội thoại.

Tuần 14 học RLHF và DPO, và dùng lại gần như mọi thứ của tuần này: model SFT từ Lab 10 là điểm xuất phát, LoRA/QLoRA vẫn là cách để vừa 8 GB, và tập chấm 50 câu cùng giám khảo LLM vẫn là cách đo. Điểm khác nằm ở dữ liệu và hàm loss: thay vì một câu trả lời mẫu cho mỗi prompt, ta có một cặp câu trả lời "được chọn" và "bị loại".

### Hiểu lầm thường gặp

- **"SFT là một thuật toán train khác."** Vẫn là cross-entropy và vòng train của tuần 10; chỉ dữ liệu (cặp prompt, response theo chat template) và mask là khác (mục 1, 3).
- **"Đưa file `messages` vào TRL thì nó tự che lượt user."** `assistant_only_loss` mặc định là `False` và cần template có `{% generation %}`. Chỉ dữ liệu prompt-completion mới được che mặc định. mlx\_lm cũng chỉ che khi có `--mask-prompt` (mục 3).
- **"Che prompt thì vẫn chia loss cho độ dài cả chuỗi."** Chia cho số token được tính: 3,689 / 2 = 1,844 chứ không phải 3,689 / 4 (mục 3).
- **"Grad checkpointing hoặc batch nhỏ là đủ để full fine-tune 1,5B trên 8 GB."** Chúng không đụng tới phần cố định 16 byte mỗi tham số, và riêng phần đó đã là 24,7 GB (mục 4).
- **"B = 0 thì gradient bằng 0, LoRA không học được."** Chỉ gradient của A bằng 0 ở bước đầu, vì nó nhân với B. Gradient của B khác 0 vì A ngẫu nhiên. Chạy thử với ma trận 8 × 8, r = 2: bước 1 có |gA| = 0 và |gB| = 5,15, bước 2 thì |gA| = 2,35. Nếu khởi tạo cả A và B bằng 0 thì mới thật sự kẹt.
- **"r càng lớn càng tốt."** Bảng 6 của bài LoRA cho r = 1 đến 64 gần như bằng nhau khi gắn vào W\_q, W\_v, và bài QLoRA thấy r không ảnh hưởng rõ. Chọn target modules (mục 6) và dữ liệu quan trọng hơn.
- **"Đổi r không ảnh hưởng tốc độ học."** Hệ số là α/r: giữ α = 16 và tăng r từ 16 lên 64 thì đường LoRA bị nhân 0,25 thay vì 1 (mục 8).
- **"LoRA dùng lr giống full fine-tune."** TRL mặc định 2e-5 cho full fine-tune nhưng khuyên khoảng 1e-4 với LoRA; bài LoRA và QLoRA dùng 1e-4 đến 2e-4 cho model lớn (mục 8).
- **"QLoRA train trọng số 4 bit."** Trọng số 4 bit đóng băng, chỉ được giải lượng tử về bf16 để tính; chỉ A và B (16 bit) được cập nhật (mục 7).
- **"4 bit là 0,5 byte mỗi tham số, xong."** Còn hằng số của mỗi khối: 4,5 bit nếu không có double quantization, 4,127 bit nếu có. Con số đo thật còn cao hơn nữa: 5.048 MB cho model gốc 4 bit của LLaMA 7B trong bài QLoRA (mục 7).
- **"Train loss giảm là model đang tốt lên."** Trong `s8_overfit.py`, train loss giảm suốt 6400 bước, nhưng validation loss tốt nhất ở bước 800 rồi tăng gần gấp đôi (mục 8).
- **"Giám khảo LLM thay hẳn được người chấm."** Bài QLoRA đo được Fleiss κ = 0,25 giữa GPT-4 và người ở mức từng câu. Giám khảo dùng tốt để so model, nhưng phải chấm tay một phần để kiểm (mục 9).

Nguồn đã mở (22/10/2026): [InstructGPT](https://arxiv.org/abs/2203.02155), [LoRA (PDF)](https://arxiv.org/pdf/2106.09685) và [bản HTML v1](https://arxiv.org/html/2106.09685v1), [QLoRA (PDF)](https://arxiv.org/pdf/2305.14314) và [bản ar5iv](https://ar5iv.labs.arxiv.org/html/2305.14314), [TRL SFTTrainer](https://huggingface.co/docs/trl/main/en/sft_trainer), [mlx-lm LORA.md](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md), [PEFT LoraConfig](https://huggingface.co/docs/peft/v0.17.0/en/package_reference/lora), [Transformers: bitsandbytes](https://huggingface.co/docs/transformers/quantization/bitsandbytes), [config.json Qwen2.5-0.5B](https://huggingface.co/Qwen/Qwen2.5-0.5B/raw/main/config.json), [config.json Qwen2.5-Coder-1.5B](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B/blob/94fddf431e34febf6c1e297d26d30c95c4f43262/config.json), [file Qwen2.5-1.5B](https://huggingface.co/Qwen/Qwen2.5-1.5B/tree/main). Không mở được: trang abs của LoRA và QLoRA trên arXiv, config.json của Qwen2.5-1.5B bản gốc; các số liên quan đã lấy từ bản PDF/HTML và kiểm chéo như ghi ở mục 4.

## Lab 9 — Chạy LLM mở trên Mac và PC

Từ tuần 10 đến tuần 12 bạn chạy GPT tự viết, 13,9 triệu tham số. Lab này chạy một model mở thật: Qwen2.5-1.5B-Instruct, khoảng 1,54 tỷ tham số, ở dạng 4 bit. Trên Mac dùng `mlx-lm`, trên PC dùng Ollama (tùy chọn thêm llama.cpp). Có tám bước: (0) môi trường, (1) tính trần tok/s theo băng thông, (2) chạy trên Mac, (3) chạy trên PC và đo, (4) gọi server bằng Python, (5) in chat template, (6) so base với instruct, (7) README.

Mục tiêu số: một bảng so trần tok/s với tok/s đo được trên máy bạn. Trần là khoảng 453 tok/s trên RTX 5060 (GGUF Q4\_K\_M, file 0,99 GB) và 115 tok/s trên MacBook Air M3 (MLX 4 bit nhóm 64, cỡ 0,87 GB, như Bài giảng 2). Số đo phải nhỏ hơn trần; lớn hơn trần nghĩa là bạn đang đọc nhầm dòng.

Về các con số: `bandwidth.py`, `count_lora.py`, `make_data.py`, `grade.py` đã chạy thật bằng Python 3.13 thuần trên máy soạn bài; `client_openai.py` đã chạy thật với một server giả trả lời theo khuôn OpenAI. Máy soạn bài không có torch, mlx, GPU và không vào được Hugging Face, nên các script còn lại chỉ qua `py_compile` và đối chiếu tài liệu. Mọi số tok/s, loss, điểm chấm là của bạn; bài để ô `___`.

Nguồn đã mở (22/10/2026): [README mlx-lm](https://github.com/ml-explore/mlx-lm), [LORA.md của mlx-lm](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md), [model card mlx-community/Qwen2.5-0.5B-Instruct-4bit](https://huggingface.co/mlx-community/Qwen2.5-0.5B-Instruct-4bit) (cách dùng `mlx_lm.server`), [trang PromptLayer](https://www.promptlayer.com/models/qwen25-15b-instruct-4bit) dẫn tới repo mlx-community/Qwen2.5-1.5B-Instruct-4bit, [bartowski/Qwen2.5-1.5B-Instruct-GGUF](https://huggingface.co/bartowski/Qwen2.5-1.5B-Instruct-GGUF), [Qwen docs: Ollama](https://qwen.readthedocs.io/en/v2.5/run_locally/ollama.html), [Ollama: OpenAI compatibility](https://docs.ollama.com/api/openai-compatibility.md), [README llama-bench](https://docs.rs/crate/llama-cpp-sys-4/0.4.4/source/llama.cpp/tools/llama-bench/README.md), [README llama.cpp](https://github.com/ggml-org/llama.cpp). Không mở được trang model chính của mlx-community/Qwen2.5-1.5B-Instruct-4bit, mã nguồn `generate.py` của mlx-lm và README `llama-server`; chỗ nào dựa vào chúng, bài ghi "kiểm bằng `-h`".

### Cấu trúc thư mục

```
ai-roadmap/week13/
├── bandwidth.py          # Lab 9 bước 1 — trần tok/s (không cần torch)
├── client_openai.py      # Lab 9 bước 4 — gọi Ollama / llama-server / mlx_lm.server bằng requests
├── chat_template.py      # Lab 9 bước 5 — in template (cần transformers)
├── base_vs_instruct.py   # Lab 9 bước 6 — --backend hf (PC) hoặc mlx (Mac)
├── make_data.py          # Lab 10 bước 1 — 400 mẫu, chia 300/50/50 (không cần torch)
├── count_lora.py         # Lab 10 bước 2 — đếm tham số LoRA từ config (không cần torch)
├── grade.py              # Lab 10 bước 3, 7 — chấm 50 câu test
├── predict_mlx.py        # Lab 10 — Mac: sinh trả lời 50 câu
├── predict_hf.py         # Lab 10 — PC: sinh trả lời 50 câu (+ adapter)
├── qlora_train.py        # Lab 10 bước 5 — PC: QLoRA bằng TRL + PEFT
├── data/mlx/             # train.jsonl, valid.jsonl, test.jsonl dạng messages
├── data/trl/             # cùng dữ liệu, dạng prompt / completion
├── preds/                # truoc_*.jsonl, sau_*.jsonl
├── adapters/, fused_model/, out_qlora/   # không commit
└── README.md             # Lab 9 bước 7, Lab 10 bước 8
```

`.gitignore` gồm `.venv/`, `adapters/`, `fused_model/`, `out_qlora/`, `*.gguf`. Model tải về nằm trong cache của Hugging Face (`~/.cache/huggingface/`) hoặc của Ollama, không nằm trong repo.

### Bước 0 — Môi trường

Mục tiêu: mỗi máy có một cách chạy model và một môi trường Python gọi được nó.

**MacBook Air M3:**

```bash
mkdir -p ai-roadmap/week13 && cd ai-roadmap/week13
python3 -m venv .venv && source .venv/bin/activate
pip install mlx-lm requests
mlx_lm.generate -h | head -40      # xem tên cờ thật của bản bạn cài
python -c "import mlx_lm, transformers; print(transformers.__version__)"
```

**PC RTX 5060:** cài Ollama từ [ollama.com](https://ollama.com) (bộ cài Windows hoặc lệnh cài trên Linux). Môi trường Python dùng lại môi trường có torch CUDA của tuần 11–12, rồi cài thêm:

```bash
cd ai-roadmap/week13
pip install requests transformers
ollama --version
python -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))"
```

Kết quả kỳ vọng: Mac in ra phần trợ giúp của `mlx_lm.generate` và một số phiên bản transformers (mlx-lm dùng tokenizer của transformers). PC in phiên bản Ollama, rồi `True NVIDIA GeForce RTX 5060`.

Tự kiểm tra:

- Trong phần trợ giúp của `mlx_lm.generate`, bạn tìm được cờ `--model`, `--prompt`, `--adapter-path` và cờ đặt số token tối đa. Ghi tên cờ đó vào README.

### Bước 1 — Tính trần tok/s trước khi đo

Mục tiêu: biết trước con số tối đa có thể đạt, để khi đo xong bạn biết mình đạt bao nhiêu phần trăm.

Khi decode một chuỗi, mỗi token mới phải đọc gần như toàn bộ trọng số từ bộ nhớ. Trần = băng thông / số byte trọng số (Tuần 12, Bài giảng 2, mục 4). Script đếm tham số từ `config.json` theo đúng công thức của Tuần 12 (q, k, v có bias; GQA 2 head KV; SwiGLU; embedding dùng chung với lm\_head), rồi chia băng thông.

```python
# bandwidth.py — trần tok/s khi decode 1 chuỗi = băng thông / số byte trọng số đọc mỗi token
# python bandwidth.py                                  # dùng config Qwen2.5-1.5B gõ sẵn bên dưới
# python bandwidth.py --config duong/dan/config.json   # đọc config.json thật trên máy bạn
# python bandwidth.py --file Qwen2.5-1.5B-Instruct-Q4_K_M.gguf --file ~/.cache/.../model.safetensors
import argparse
import json
import os

QWEN25_15B = {  # các trường của config.json Qwen2.5-1.5B(-Instruct); mở file thật để so
    "hidden_size": 1536, "intermediate_size": 8960, "num_hidden_layers": 28,
    "num_attention_heads": 12, "num_key_value_heads": 2, "vocab_size": 151936,
    "tie_word_embeddings": True,
}
BW = {"RTX 5060 (448 GB/s)": 448e9, "Mac M3 (100 GB/s)": 100e9}   # số của Tuần 12, Bài giảng 2 mục 4


def dem_tham_so(c):
    d, h, L, V = c["hidden_size"], c["intermediate_size"], c["num_hidden_layers"], c["vocab_size"]
    hd = d // c["num_attention_heads"]
    kv = c["num_key_value_heads"] * hd
    attn = d * d + d + 2 * (d * kv + kv) + d * d     # q (có bias), k, v (có bias), o (không bias)
    mlp = 3 * d * h                                  # gate, up, down của SwiGLU
    lop = attn + mlp + 2 * d                         # + 2 RMSNorm
    emb = V * d
    tong = L * lop + d + emb + (0 if c.get("tie_word_embeddings") else emb)
    return tong, L * lop, emb


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=None)
    ap.add_argument("--file", action="append", default=[], help="file trọng số thật để lấy số byte")
    args = ap.parse_args()

    cfg = json.load(open(args.config)) if args.config else QWEN25_15B
    N, N_lop, N_emb = dem_tham_so(cfg)
    print(f"Tham so: tong {N:,} | trong {cfg['num_hidden_layers']} lop {N_lop:,} | embedding {N_emb:,}")
    print("Moi token decode doc gan nhu toan bo trong so (embedding buoc dau chi doc 1 hang, nhung lm_head doc ca ma tran)")

    rows = [("bf16, 16 bit", N * 2),
            ("Q8_0, ~8,5 bit", N * 8.5 / 8),
            ("MLX 4-bit nhom 64, ~4,5 bit", N * 4.5 / 8)]
    for f in args.file:
        f = os.path.expanduser(f)
        rows.append((os.path.basename(f)[:28] + " (file that)", os.path.getsize(f)))

    for ten, byte in rows:
        tran = " | ".join(f"{k.split(' (')[0]} <= {bw / byte:6.0f} tok/s" for k, bw in BW.items())
        print(f"{ten:40s} {byte / 1e9:5.2f} GB ({byte * 8 / N:4.2f} bit/trong so) -> {tran}")

    # GGUF Q4_K_M của bartowski: trang model ghi 0.99GB (không tải được trong lúc soạn bài)
    gguf = 0.99e9
    print(f"{'Q4_K_M (theo trang bartowski, 0,99 GB)':40s} {gguf / 1e9:5.2f} GB ({gguf * 8 / N:4.2f} bit/trong so) -> "
          + " | ".join(f"{k.split(' (')[0]} <= {bw / gguf:6.0f} tok/s" for k, bw in BW.items()))
```

Chạy: `python bandwidth.py`. Kết quả thật trên máy soạn bài:

```bash
Tham so: tong 1,543,714,304 | trong 28 lop 1,310,339,072 | embedding 233,373,696
Moi token decode doc gan nhu toan bo trong so (embedding buoc dau chi doc 1 hang, nhung lm_head doc ca ma tran)
bf16, 16 bit                              3.09 GB (16.00 bit/trong so) -> RTX 5060 <=    145 tok/s | Mac M3 <=     32 tok/s
Q8_0, ~8,5 bit                            1.64 GB (8.50 bit/trong so) -> RTX 5060 <=    273 tok/s | Mac M3 <=     61 tok/s
MLX 4-bit nhom 64, ~4,5 bit               0.87 GB (4.50 bit/trong so) -> RTX 5060 <=    516 tok/s | Mac M3 <=    115 tok/s
Q4_K_M (theo trang bartowski, 0,99 GB)    0.99 GB (5.13 bit/trong so) -> RTX 5060 <=    453 tok/s | Mac M3 <=    101 tok/s
```

Cách đọc:

- Bộ số trong `QWEN25_15B` gõ từ trí nhớ, không mở được `config.json` trong lúc soạn. Hai phép kiểm chéo cho thấy nó khớp: tổng 1,54 tỷ, và dòng Q8\_0 ra 1,64 GB trong khi trang bartowski ghi file Q8\_0 nặng 1.65GB. Sau Bước 2 hoặc 3, chạy lại với `--config` trỏ vào file thật và `--file` trỏ vào file trọng số thật.
- Q4\_K\_M ra 5,13 bit mỗi trọng số chứ không phải 4,5: Q4\_K\_M giữ một số tensor ở loại 6 bit, và embedding 233 triệu tham số chiếm 15% model nhỏ này. Bài giảng 1 mục 8 ra trần 400 tok/s vì dùng file Q4\_K\_M của Qwen (1,12 GB), còn ở đây là file Q4\_K\_M của bartowski (0,99 GB, trần 453 tok/s): hai file khác nhau nên số khác.
- Embedding và lm\_head dùng chung một ma trận (`tie_word_embeddings`), nên chỉ đếm một lần. Bước decode vẫn phải đọc cả ma trận đó ở lm\_head.

Tự kiểm tra:

- Tính tay dòng Q4\_K\_M: 448 / 0,99 ≈ 452,5 và 100 / 0,99 ≈ 101,0 token/giây.
- Giải thích vì sao bf16 trên M3 chỉ được 32 tok/s dù model chỉ có 1,5 tỷ tham số.

### Bước 2 — Mac: chạy model 4 bit bằng mlx-lm

Mục tiêu: sinh văn bản bằng một model mở và ghi lại hai tốc độ: prefill (đọc prompt) và decode (sinh token).

```bash
mlx_lm.generate --model mlx-community/Qwen2.5-1.5B-Instruct-4bit \
  --prompt "Viết một đoạn khoảng 150 chữ về Hà Nội mùa thu."
```

Lần đầu lệnh tải model (cỡ 0,9 GB) vào `~/.cache/huggingface/hub/`. `mlx_lm.generate` tự áp chat template của model lên prompt. Cuối output có các dòng số token và tốc độ (tokens-per-sec) cho phần prompt và phần sinh, kèm bộ nhớ đỉnh. Máy soạn bài không chạy được mlx nên không chép nguyên các dòng đó ra đây. Bạn chép chúng vào README.

Chạy 3 lần, lấy lần giữa (lần 1 còn tốn thời gian nạp). Nếu output bị cắt sớm, tăng số token tối đa bằng cờ bạn ghi ở Bước 0. Sau đó lấy số byte thật và tính lại trần:

```bash
M=~/.cache/huggingface/hub/models--mlx-community--Qwen2.5-1.5B-Instruct-4bit
du -shL $M
CFG=$(find -L $M/snapshots -name config.json | head -1)
W=$(find -L $M/snapshots -name "*.safetensors" | head -1)
python bandwidth.py --config $CFG --file $W
```

Kết quả kỳ vọng (ước lượng): file trọng số cỡ 0,8–0,9 GB, trần trên M3 khoảng 110–120 tok/s. Tốc độ sinh đo được thấp hơn trần. Prefill nhanh hơn decode nhiều lần, vì prefill xử lý cả prompt trong một lượt đọc trọng số.

Bật server tương thích OpenAI cho Bước 4 (để cửa sổ này chạy, mở terminal khác):

```bash
mlx_lm.server --model mlx-community/Qwen2.5-1.5B-Instruct-4bit --port 8000
```

Tự kiểm tra:

- Bạn có hai con số khác nhau: tok/s của prompt và tok/s của phần sinh. Số đem so với trần là số của phần sinh.
- Prompt 150 chữ tiếng Việt chỉ vài chục token; số token prompt in ra lớn hơn số đó vì đã cộng các token của chat template (xem Bước 5).

### Bước 3 — PC: Ollama, rồi (tùy chọn) llama-bench

Mục tiêu: chạy cùng model ở dạng GGUF trên RTX 5060 và đọc đúng hai tốc độ.

```bash
ollama pull qwen2.5:1.5b
ollama show qwen2.5:1.5b          # ghi lại dòng quantization và context length
ollama run qwen2.5:1.5b --verbose "Viết một đoạn khoảng 150 chữ về Hà Nội mùa thu."
ollama ps                          # model đang nằm trên GPU hay CPU
```

Theo [trang Ollama của Qwen](https://qwen.readthedocs.io/en/v2.5/run_locally/ollama.html), tag `qwen2.5:1.5b` là bản Instruct; Ollama không phát bản base. Vì vậy Bước 6 trên PC dùng transformers. `--verbose` in thêm các dòng thời gian sau câu trả lời. Một mẫu thật (của [một bài viết khác](https://setevoy.substack.com/p/ai-introduction-to-ollama-for-local), không phải máy bạn):

```bash
prompt eval count:    6 token(s)
prompt eval duration: 22.769095ms
prompt eval rate:     263.52 tokens/s
eval count:           208 token(s)
eval duration:        3.905018925s
eval rate:            53.26 tokens/s
```

`prompt eval rate` là tốc độ prefill. `eval rate` là tốc độ decode, số đem so với trần. Chạy lệnh `run` 3 lần, lấy lần giữa.

**Tùy chọn, llama.cpp:** tải bản dựng sẵn có CUDA từ trang releases của [llama.cpp](https://github.com/ggml-org/llama.cpp), rồi tải đúng file GGUF Q4\_K\_M của bartowski:

```bash
pip install -U huggingface_hub          # từ v1.0 lệnh CLI là hf; huggingface-cli đã bị bỏ
hf download bartowski/Qwen2.5-1.5B-Instruct-GGUF --include "Qwen2.5-1.5B-Instruct-Q4_K_M.gguf" --local-dir ./
llama-bench -m Qwen2.5-1.5B-Instruct-Q4_K_M.gguf -p 512 -n 128 -r 5
python bandwidth.py --file Qwen2.5-1.5B-Instruct-Q4_K_M.gguf
```

Theo [README llama-bench](https://docs.rs/crate/llama-cpp-sys-4/0.4.4/source/llama.cpp/tools/llama-bench/README.md), `-p` là số token prompt (mặc định 512), `-n` số token sinh (mặc định 128), `-r` số lần lặp (mặc định 5), `-ngl` số lớp đưa lên GPU (mặc định -1). Bảng in ra có cột `test` và `t/s`: dòng `pp 512` là prefill, dòng `tg 128` là decode, mỗi số có dạng trung bình ± độ lệch. Nếu muốn dùng server của llama.cpp cho Bước 4: bản zip thường có `llama-server`, còn README hiện tại viết lệnh mới `llama serve`. Chạy `--help` của bản bạn có để biết cờ nạp file (`-m`) và cờ đặt cổng (README server ghi -m và --port, cổng mặc định 8080).

Kết quả kỳ vọng (ước lượng): `ollama ps` ghi model chạy 100% trên GPU (1 GB trọng số vừa dư trong 8 GB). `eval rate` và `tg 128` thấp hơn trần 453 tok/s, thường còn khoảng một nửa hoặc ít hơn. Model 1,5 tỷ quá nhỏ nên chi phí gọi kernel chiếm phần lớn, giống GPT Lab 5 ở Tuần 12. `pp 512` cao hơn `tg 128` nhiều lần.

Tự kiểm tra:

- `eval rate` của bạn nhỏ hơn 453. Nếu lớn hơn, bạn đang đọc dòng `prompt eval rate`.
- `ollama ps` ghi GPU. Nếu ghi CPU, `eval rate` sẽ chỉ còn cỡ vài chục tok/s và cần xem lại driver.

### Bước 4 — Gọi server bằng Python

Mục tiêu: gọi model như gọi một API, bằng HTTP thuần, để thấy "API tương thích OpenAI" chỉ là một POST với JSON.

Ollama phục vụ ở `http://localhost:11434/v1/`. Theo [trang OpenAI compatibility của Ollama](https://docs.ollama.com/api/openai-compatibility.md), các trường `temperature`, `max_tokens`, `seed`, `stream` được hỗ trợ. Client phải gửi một API key nhưng Ollama bỏ qua nó. Trên Mac, `mlx_lm.server` ở Bước 2 nghe cổng 8000.

```python
# client_openai.py — gọi server tương thích OpenAI (Ollama, llama-server, mlx_lm.server) bằng requests
# PC, Ollama:      python client_openai.py --base http://localhost:11434/v1 --model qwen2.5:1.5b
# PC, llama.cpp:   python client_openai.py --base http://localhost:8080/v1 --model qwen
# Mac, mlx:        python client_openai.py --base http://localhost:8000/v1 --model mlx-community/Qwen2.5-1.5B-Instruct-4bit
import argparse
import csv
import time

import requests

ap = argparse.ArgumentParser()
ap.add_argument("--base", default="http://localhost:11434/v1")
ap.add_argument("--model", default="qwen2.5:1.5b")
ap.add_argument("--max_tokens", type=int, default=256)
ap.add_argument("--repeats", type=int, default=3)
ap.add_argument("--out", default="client_tok_s.csv")
args = ap.parse_args()

PROMPTS = [
    "Giải thích KV cache trong 5 câu ngắn.",
    "Viết một đoạn khoảng 150 chữ về Hà Nội mùa thu.",
    "Liệt kê 10 loại trái cây Việt Nam, mỗi loại một dòng kèm một câu mô tả.",
]


def goi(prompt):
    body = {"model": args.model, "messages": [{"role": "user", "content": prompt}],
            "max_tokens": args.max_tokens, "temperature": 0.0, "seed": 0, "stream": False}
    t0 = time.perf_counter()
    r = requests.post(f"{args.base}/chat/completions", json=body,
                      headers={"Authorization": "Bearer khong-can"}, timeout=600)
    dt = time.perf_counter() - t0
    r.raise_for_status()
    j = r.json()
    text = j["choices"][0]["message"]["content"]
    u = j.get("usage") or {}
    n_out = u.get("completion_tokens")
    n_in = u.get("prompt_tokens")
    return text, n_in, n_out, dt


print("lan dau (nap model, warmup):", goi("Xin chào")[3], "giay")
rows = []
for p in PROMPTS:
    best = None
    for _ in range(args.repeats):
        text, n_in, n_out, dt = goi(p)
        best = (text, n_in, n_out, dt) if best is None or dt < best[3] else best
    text, n_in, n_out, dt = best
    tok_s = n_out / dt if n_out else float("nan")
    rows.append({"prompt": p[:40], "prompt_tokens": n_in, "completion_tokens": n_out,
                 "giay": round(dt, 3), "tok_s_ca_prefill": round(tok_s, 1)})
    print(f"{p[:40]:42s} in {n_in} | out {n_out} | {dt:6.2f} s | {tok_s:6.1f} tok/s (tinh ca prefill, mang)")
    print("   ->", text[:120].replace("\n", " "), "...")

with open(args.out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print("da ghi", args.out)
```

Script đã chạy thật với một server giả (luôn trả đủ `max_tokens` token sau 0,05 giây), để kiểm phần gửi, đọc JSON và ghi CSV. Số tok/s dưới đây là của server giả, không phải của model:

```bash
Giải thích KV cache trong 5 câu ngắn.      in 20 | out 50 |   0.05 s |  959.4 tok/s (tinh ca prefill, mang)
```

Cách đọc số thật của bạn: script đo từ lúc gửi đến lúc nhận đủ, nên thời gian gồm cả prefill và HTTP. Số này vì vậy hơi thấp hơn `eval rate`. Nếu `usage` không có trong phản hồi (tùy server), cột tok/s in `nan`; khi đó dùng số của Bước 2–3.

Tự kiểm tra:

- Chạy hai lần với `temperature: 0.0`, câu trả lời giống nhau. Đổi thành 1.0 trong `body`, câu trả lời đổi.
- Giải thích vì sao cột `prompt_tokens` lớn hơn số từ của prompt.

### Bước 5 — In chat template ra xem

Mục tiêu: thấy chuỗi thật mà model nhận được khi bạn gửi một danh sách `messages`.

```python
# chat_template.py — in chat template của tokenizer và chuỗi thật mà model nhìn thấy
# python chat_template.py --model Qwen/Qwen2.5-1.5B-Instruct
# python chat_template.py --model mlx-community/Qwen2.5-1.5B-Instruct-4bit     # Mac, cùng tokenizer
import argparse

from transformers import AutoTokenizer

ap = argparse.ArgumentParser()
ap.add_argument("--model", default="Qwen/Qwen2.5-1.5B-Instruct")
args = ap.parse_args()

tok = AutoTokenizer.from_pretrained(args.model)
print("===== chat_template (500 ky tu dau) =====")
print((tok.chat_template or "(khong co)")[:500])

msgs = [{"role": "system", "content": "Bạn là trợ lý nói tiếng Việt."},
        {"role": "user", "content": "Thủ đô của Việt Nam là gì?"}]
s = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
print("===== chuoi sau khi ap template (add_generation_prompt=True) =====")
print(repr(s))
ids = tok.apply_chat_template(msgs, tokenize=True, add_generation_prompt=True)
if isinstance(ids, dict) or hasattr(ids, "keys"):          # vài bản transformers trả về BatchEncoding
    ids = ids["input_ids"]
print("so token:", len(ids))
print("token dac biet:", [t for t in tok.convert_ids_to_tokens(ids) if t.startswith("<|")])

s2 = tok.apply_chat_template(msgs[1:], tokenize=False, add_generation_prompt=True)
print("===== bo system =====")
print(repr(s2))
```

Chạy: `python chat_template.py`. Chỉ tải tokenizer (vài MB), không tải trọng số. Kết quả kỳ vọng: chuỗi có dạng mà [trang bartowski](https://huggingface.co/bartowski/Qwen2.5-1.5B-Instruct-GGUF) ghi là prompt format của model này:

```
<|im_start|>system
{system_prompt}<|im_end|>
<|im_start|>user
{prompt}<|im_end|>
<|im_start|>assistant
```

`add_generation_prompt=True` thêm dòng `<|im_start|>assistant\n` cuối cùng, để model hiểu lượt tiếp theo là của nó. Khi bỏ tin nhắn system, template của Qwen2.5 tự chèn một câu system mặc định (ước lượng: câu "You are Qwen, created by Alibaba Cloud…", cũng là câu SYSTEM trong ví dụ Modelfile của trang Ollama của Qwen). Ollama, mlx-lm và llama.cpp đều áp template này giúp bạn ở Bước 2–4. Lab 10 dùng lại đúng template này khi train, nên lúc dùng model sau fine-tune cũng phải dùng nó.

Tự kiểm tra:

- Đếm trên chuỗi in ra: có 3 lần `<|im_start|>` và 2 lần `<|im_end|>`.
- Giải thích vì sao gửi chuỗi thô "Thủ đô của Việt Nam là gì?" không qua template vào model Instruct cũng là một cách dùng sai.

### Bước 6 — So base với instruct trên cùng một prompt

Mục tiêu: thấy bằng mắt SFT đổi hành vi của cùng một kiến trúc. Base là model chỉ mới pretrain, viết tiếp văn bản. Instruct là base đã qua SFT (và các bước sau đó), trả lời câu hỏi.

```python
# base_vs_instruct.py — cùng một prompt, đưa thô (không template) và qua chat template, cho base và instruct
# PC (torch + transformers): python base_vs_instruct.py --backend hf
# Mac (mlx-lm):              python base_vs_instruct.py --backend mlx
import argparse

ap = argparse.ArgumentParser()
ap.add_argument("--backend", choices=["hf", "mlx"], default="hf")
ap.add_argument("--max_new", type=int, default=80)
ap.add_argument("--out", default="base_vs_instruct.txt")
args = ap.parse_args()

MODELS = {"hf": ["Qwen/Qwen2.5-1.5B", "Qwen/Qwen2.5-1.5B-Instruct"],
          "mlx": ["Qwen/Qwen2.5-1.5B", "mlx-community/Qwen2.5-1.5B-Instruct-4bit"]}
PROMPT = "Thủ đô của Việt Nam là"
QUESTION = "Thủ đô của Việt Nam là gì? Trả lời một câu."

if args.backend == "hf":
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    dev = "cuda" if torch.cuda.is_available() else "cpu"

    def load(name):
        tok = AutoTokenizer.from_pretrained(name)
        model = AutoModelForCausalLM.from_pretrained(name, dtype=torch.bfloat16).to(dev).eval()
        return model, tok

    def gen(model, tok, text):
        ids = tok(text, return_tensors="pt").to(dev)
        with torch.no_grad():
            out = model.generate(**ids, max_new_tokens=args.max_new, do_sample=False)
        return tok.decode(out[0, ids["input_ids"].shape[1]:], skip_special_tokens=False)
else:
    from mlx_lm import generate, load as mlx_load

    def load(name):
        return mlx_load(name)

    def gen(model, tok, text):
        return generate(model, tok, prompt=text, verbose=False)   # lấy mẫu tham lam theo mặc định

lines = []
for name in MODELS[args.backend]:
    model, tok = load(name)
    chat = tok.apply_chat_template([{"role": "user", "content": QUESTION}], tokenize=False,
                                   add_generation_prompt=True)
    for kieu, text in [("tho", PROMPT), ("tho_cau_hoi", QUESTION), ("chat_template", chat)]:
        out = gen(model, tok, text)
        lines.append(f"### {name} | {kieu}\n{out!r}\n")
        print(lines[-1])
    del model

open(args.out, "w", encoding="utf-8").write("\n".join(lines))
print("da ghi", args.out)
```

Mỗi model chạy ba kiểu đầu vào: câu dở ("Thủ đô của Việt Nam là"), câu hỏi thô, và câu hỏi qua chat template. Base trên Mac là repo gốc `Qwen/Qwen2.5-1.5B` ở bf16 (cỡ 3,1 GB); README mlx-lm ghi `--model` nhận cả repo không thuộc mlx-community. Trên PC cả hai model bf16 cũng vừa 8 GB, chạy lần lượt. Script chưa chạy được trên máy soạn bài (không có torch, mlx); đã qua `py_compile`.

Kết quả kỳ vọng (ước lượng, xem định tính, không phải số):

| Đầu vào | Base | Instruct |
| --- | --- | --- |
| Câu dở | Viết tiếp "Hà Nội…" rồi nói lan sang câu khác, không tự dừng trước 80 token | Cũng viết tiếp, ngắn hơn |
| Câu hỏi thô | Có thể lặp câu hỏi, liệt kê thêm câu hỏi khác kiểu đề thi | Thường vẫn trả lời được |
| Qua chat template | Không đoán trước được: có base đã thấy dữ liệu hội thoại lúc pretrain | Một câu "Hà Nội", kết thúc bằng `<\|im_end\|>` |

Tự kiểm tra:

- Trong output của Instruct qua chat template có token `<|im_end|>` (script in cả token đặc biệt). Đó là dấu model đã học chỗ dừng ở SFT.
- Viết một câu: khác biệt giữa hai cột đến từ kiến trúc hay từ dữ liệu?

### Bước 7 — README

Mục tiêu: ghi số của máy bạn vào `README.md` của tuần. Cột trần đã có sẵn từ Bước 1; sửa nếu `bandwidth.py --file` cho số khác.

```markdown
# Tuần 13 — Lab 9: chạy LLM mở

## Máy
- Máy: ___, phiên bản mlx-lm / Ollama / llama.cpp: ___
- Cờ đặt số token tối đa của mlx_lm.generate: ___

## Trần và số đo (decode 1 chuỗi)
| Máy | Công cụ | File, GB | Trần tok/s | Prefill đo tok/s | Decode đo tok/s | Decode / trần |
| --- | --- | --- | --- | --- | --- | --- |
| RTX 5060 | Ollama qwen2.5:1.5b | ___ | ___ | ___ | ___ | ___ |
| RTX 5060 | llama-bench Q4_K_M | 0,99 | 453 | ___ (pp 512) | ___ (tg 128) | ___ |
| M3 | mlx 4-bit | ___ | ___ | ___ | ___ | ___ |
| (máy bạn) | client_openai.py | — | — | — | ___ (gồm prefill) | — |

## Chat template
- Số token của prompt 2 tin nhắn sau template: ___
- Bỏ system thì template chèn gì: ___

## Base và instruct (base_vs_instruct.txt)
- Câu dở: base ___ | instruct ___
- Qua chat template: base ___ | instruct ___

## Trả lời
1. Vì sao decode chỉ đạt ___% trần, còn prefill nhanh hơn decode ___ lần? ___
2. Nếu chuyển sang Q8_0 (1,65 GB) thì trần và số đo thay đổi thế nào (đo thử nếu có thời gian)? ___
```

Tự kiểm tra:

- Cột "Decode / trần" mọi dòng nhỏ hơn 1.
- `git status` có `client_tok_s.csv` và `base_vs_instruct.txt`, không có file `.gguf` hay `.safetensors`.

### Nếu bị kẹt (Lab 9)

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| `mlx_lm.generate: command not found` | Chưa kích hoạt `.venv` | `source .venv/bin/activate`, hoặc `python -m mlx_lm generate …` |
| Mac báo lỗi khi `pip install mlx-lm` | Python của Intel/Rosetta, không phải arm64 | `python3 -c "import platform; print(platform.machine())"` phải in `arm64` |
| Tải model dừng ở 401/403 | Repo cần đăng nhập, hoặc gõ sai tên | Kiểm tên repo từng ký tự; `hf auth login` nếu repo yêu cầu |
| `requests.exceptions.ConnectionError` | Server chưa chạy, hoặc sai cổng | Ollama 11434, mlx\_lm.server cổng bạn đặt (8000), llama.cpp cổng bạn đặt |
| HTTP 404 `model not found` | `--model` khác tên trong `ollama list` | Dùng đúng tên `qwen2.5:1.5b` |
| `eval rate` chỉ vài chục tok/s trên PC | Model đang chạy CPU | `ollama ps`; cập nhật driver NVIDIA; đóng chương trình đang chiếm VRAM |
| Số đo lớn hơn trần | Đọc nhầm dòng prefill (`prompt eval rate`, `pp 512`) | Chỉ so dòng decode (`eval rate`, `tg 128`, tốc độ sinh) |
| `base_vs_instruct.py --backend hf` báo `CUDA out of memory` | Hai model còn nằm trên GPU, hoặc Ollama đang giữ VRAM | Tắt Ollama (`ollama stop qwen2.5:1.5b`) trước khi chạy |
| `TypeError` về `dtype` trong `from_pretrained` | transformers cũ (trước v5 dùng `torch_dtype`) | `pip install -U transformers`, hoặc đổi thành `torch_dtype=` |

### Tiêu chí đạt (Lab 9)

| Bước | Tiêu chí | Ngưỡng đạt | Số khi soạn bài |
| --- | --- | --- | --- |
| 0 | Môi trường | Mac: `mlx_lm.generate -h` chạy; PC: `torch.cuda.is_available()` là `True` | — |
| 1 | Trần | Giải thích được 453 tok/s (RTX 5060, Q4\_K\_M) và 115 tok/s (M3, MLX 4 bit); chạy lại với `--config`, `--file` thật | Đã chạy: 1.543.714.304 tham số |
| 2–3 | Số đo | Mỗi máy có prefill và decode tok/s, trung vị 3 lần; decode < trần | Chưa đo (không có GPU, mlx) |
| 4 | Client | `client_tok_s.csv` 3 dòng, không `nan` | Đã chạy với server giả |
| 5 | Template | Chỉ ra 3 `<\|im_start\|>`, dòng assistant cuối, system mặc định | Đã qua `py_compile` |
| 6 | Base / instruct | `base_vs_instruct.txt` đủ 6 mục; nêu được 2 khác biệt | Đã qua `py_compile` |
| 7 | README | Không còn `___`; trả lời đủ 2 câu | — |

### Kết quả kỳ vọng (Lab 9)

Các số có chữ "ước lượng" chưa đo trên RTX 5060 hay M3. Số còn lại đã tính bằng script.

| Số | Kỳ vọng | Nguồn |
| --- | --- | --- |
| Tham số Qwen2.5-1.5B | 1.543.714.304; 233.373.696 là embedding | `bandwidth.py`, đã chạy |
| Trần decode Q4\_K\_M (0,99 GB) | RTX 5060 ≤ 453, M3 ≤ 101 tok/s (bản MLX 4 bit 0,87 GB trên M3: ≤ 115) | `bandwidth.py`, đã chạy |
| Trần bf16 (3,09 GB) | RTX 5060 ≤ 145, M3 ≤ 32 tok/s | `bandwidth.py`, đã chạy |
| Decode đo được | ước lượng: dưới trần, khoảng 30–70% trần | Model nhỏ, chi phí kernel lớn |
| Prefill / decode | ước lượng: prefill nhanh hơn decode nhiều lần | Tuần 12, Bài giảng 2, mục 1 |
| VRAM khi chạy Q4\_K\_M | ước lượng: 1–2 GB (trọng số + KV cache + buffer) | File 0,99 GB |

## Lab 10 — Fine-tune LoRA và QLoRA

Lab này dạy Qwen2.5-1.5B-Instruct một việc cụ thể: đọc một câu tiếng Việt về lịch hẹn và trả lời đúng 4 dòng `NGÀY: dd/mm/yyyy`, `GIỜ: hh:mm`, `ĐỊA ĐIỂM: …`, `NGƯỜI: …`. Định dạng cố định nên chấm được bằng regex, còn từng trường thì so được với đáp án. Mac train LoRA trên model 4 bit bằng `mlx_lm.lora`; PC train QLoRA bằng transformers + PEFT + bitsandbytes + TRL. Có chín bước: (0) môi trường, (1) tạo và chia dữ liệu, (2) đếm tham số LoRA, (3) chấm model gốc, (4) LoRA trên Mac, (5) QLoRA trên PC, (6) chạy lại 50 câu test, (7) chấm và chấm tay, (8) README.

Mục tiêu số: 300 mẫu train, 50 valid, 50 test, không câu test nào trùng train. Bảng trước/sau gồm tỉ lệ đúng định dạng và tỉ lệ đúng cả 4 trường trên 50 câu test. Ước lượng: sau fine-tune, đúng định dạng từ 48/50 trở lên.

Lab làm tiếp trong `ai-roadmap/week13/` của Lab 9. Môi trường Mac và Ollama giữ nguyên; PC cần thêm thư viện ở Bước 0.

Nguồn đã mở thêm (22/10/2026): [TRL SFTTrainer, bản v1.16.0](https://huggingface.co/docs/trl/v1.16.0/sft_trainer), [TRL SFTTrainer, bản main](https://huggingface.co/docs/trl/main/en/sft_trainer), [PEFT LoraConfig v0.17.0](https://huggingface.co/docs/peft/v0.17.0/en/package_reference/lora), [cài đặt bitsandbytes](https://huggingface.co/docs/bitsandbytes/main/installation), [diễn đàn HF về assistant\_only\_loss](https://discuss.huggingface.co/t/deprecation-of-assistant-only-loss/175041), [một adapter\_config.json do mlx-lm ghi](https://huggingface.co/venier/emails/blob/main/adapter_config.json), [bài DEV về mlx\_lm lora](https://dev.to/prashant/the-magic-of-lora-fine-tuning-with-mlx-part-4-367p). Không mở được mã nguồn `lora.py` của mlx-lm; các cờ `--learning-rate`, `--steps-per-eval`, `--steps-per-report`, `--save-every` lấy từ bài DEV và từ tên khóa trong `adapter_config.json`, nên bạn kiểm bằng `mlx_lm.lora -h` trước khi chạy.

### Bước 0 — Môi trường

Mục tiêu: Mac có `mlx_lm.lora`; PC có torch CUDA, transformers, peft, trl, bitsandbytes và bitsandbytes thấy được GPU.

**MacBook Air M3:** không cài thêm.

```bash
mlx_lm.lora -h | grep -E "train|data|iters|batch|num-layers|learning-rate|mask-prompt|adapter-path|steps-per"
```

**PC RTX 5060:**

```bash
pip install -U transformers peft trl bitsandbytes datasets accelerate
python -c "import torch, transformers, peft, trl, bitsandbytes as bnb; print(torch.__version__, torch.version.cuda, transformers.__version__, peft.__version__, trl.__version__, bnb.__version__)"
python -c "import torch; print(torch.cuda.get_device_capability(0))"
```

RTX 5060 là Blackwell, compute capability 12.0 (sm\_120). Theo [trang cài đặt bitsandbytes](https://huggingface.co/docs/bitsandbytes/main/installation), wheel pip có bản Linux x86-64 và Windows x86-64; các bản dựng cho CUDA 12.8 và 13.0–13.2 có sm120, còn bản cho CUDA 11.8–12.6 chỉ đến sm90. Trang đòi Python ≥ 3.10, PyTorch ≥ 2.4, và không nhắc tới WSL. Vậy `torch.version.cuda` in ra phải từ 12.8 trở lên. Khuyến nghị của bài (không phải của trang đó): nếu Windows gặp lỗi nạp bitsandbytes mà không sửa được trong 30 phút, chuyển sang WSL2 Ubuntu hoặc Linux và cài lại torch CUDA 12.8 trong đó.

Kết quả kỳ vọng: Mac in ra các dòng trợ giúp có `--train`, `--data`, `--iters`, `--batch-size`, `--num-layers`, `--mask-prompt`, `--adapter-path`. PC in 6 phiên bản, CUDA từ 12.8, và `(12, 0)`.

Tự kiểm tra:

- Ghi phiên bản TRL vào README. Bài này đối chiếu tài liệu TRL v1.16.0; bản khác xa có thể đổi tên tham số.

### Bước 1 — Tạo 400 mẫu và chia train / valid / test

Mục tiêu: có một tập dữ liệu nhỏ mà bạn biết chắc đáp án đúng của từng câu.

Script ghép câu từ 8 mẫu câu, 24 người, 20 địa điểm, 10 việc. Giờ được nói theo nhiều kiểu ("8 giờ rưỡi tối", "21h30"), ngày cũng vậy ("ngày 5 tháng 3 năm 2026", "mùng 5…", "12/4/2026"). Đáp án luôn viết cùng một kiểu. Mỗi mẫu ghi hai dạng: `data/mlx/` dùng khóa `messages` cho mlx-lm, `data/trl/` dùng `prompt` / `completion` dạng hội thoại cho TRL, có thêm `id` để chấm.

```python
# make_data.py — tạo 400 mẫu "trích lịch hẹn" tiếng Việt, chia 300 train / 50 valid / 50 test
# python make_data.py            # ghi data/mlx/*.jsonl (messages) và data/trl/*.jsonl (prompt/completion)
import json
import os
import random

SYSTEM = ("Bạn trích lịch hẹn từ câu của người dùng. Trả lời đúng 4 dòng, không thêm gì khác:\n"
          "NGÀY: dd/mm/yyyy\nGIỜ: hh:mm\nĐỊA ĐIỂM: ...\nNGƯỜI: ...")
NGUOI = ["chị Lan", "anh Minh", "cô Hạnh", "thầy Dũng", "bác sĩ Tuấn", "anh Khoa", "chị Thảo", "bạn Vy",
         "ông Phúc", "bà Mai", "anh Quân", "chị Ngọc", "cô Trang", "anh Hải", "chị Hương", "em Nam",
         "anh Sơn", "chị Linh", "thầy Bình", "cô Yến", "anh Đức", "chị Phương", "bạn Long", "chú Tâm"]
NOI = ["quán cà phê Cộng", "thư viện quốc gia", "phòng khám Hòa Hảo", "công viên Thống Nhất",
       "nhà hàng Sen", "văn phòng tầng 5", "sân bóng Mỹ Đình", "trường THPT Chu Văn An", "chợ Bến Thành",
       "ngân hàng Vietcombank chi nhánh Ba Đình", "phòng họp số 2", "nhà văn hóa phường", "bến xe Giáp Bát",
       "rạp chiếu phim Quốc gia", "bệnh viện Bạch Mai", "tiệm sách Tràng Tiền", "phòng gym Elite",
       "Hồ Gươm", "quán phở Thìn", "trung tâm tiếng Anh Apollo"]
VIEC = ["gặp", "họp với", "khám răng với", "ăn trưa với", "học nhóm với", "đi xem phim với",
        "phỏng vấn với", "đá bóng với", "ký hợp đồng với", "uống cà phê với"]


def gio_noi(h, m):
    """Trả về (cách nói, 'hh:mm'). h theo 24 giờ."""
    if h < 11:
        buoi, h12 = "sáng", h
    elif h < 13:
        buoi, h12 = "trưa", h if h <= 12 else h - 12
    elif h < 18:
        buoi, h12 = "chiều", h - 12
    else:
        buoi, h12 = "tối", h - 12
    if m == 0:
        phut = ""
    elif m == 30 and random.random() < 0.5:
        phut = " rưỡi"
    else:
        phut = f" {m}"
    kieu = random.random()
    if kieu < 0.7:
        noi = f"{h12} giờ{phut} {buoi}"
    else:
        noi = f"{h:02d}h{m:02d}" if m else f"{h}h"
    return noi, f"{h:02d}:{m:02d}"


def ngay_noi(d, mo, y):
    kieu = random.random()
    if kieu < 0.4:
        noi = f"ngày {d}/{mo}/{y}"
    elif kieu < 0.8:
        noi = f"ngày {d} tháng {mo} năm {y}"
    else:
        noi = f"mùng {d} tháng {mo} năm {y}" if d <= 10 else f"hôm {d}/{mo}/{y}"
    return noi, f"{d:02d}/{mo:02d}/{y}"


MAU = [
    "Nhắc tôi {viec} {nguoi} lúc {gio} {ngay} tại {noi}.",
    "{Ngay}, {gio}, tôi có hẹn {viec} {nguoi} ở {noi}.",
    "Lịch: {viec} {nguoi}, địa điểm {noi}, {gio} {ngay}.",
    "Mình hẹn {nguoi} {gio} {ngay} ở {noi} nhé, để {viec2}.",
    "Ghi giúp: {ngay} lúc {gio} {viec} {nguoi} tại {noi}.",
    "Đặt lịch {viec} {nguoi} vào {gio} {ngay}, chỗ hẹn là {noi}.",
    "{Nguoi} hẹn tôi ở {noi} lúc {gio} {ngay}.",
    "Tại {noi}, {gio} {ngay}: {viec} {nguoi}.",
]


def mot_mau():
    nguoi, noi, viec = random.choice(NGUOI), random.choice(NOI), random.choice(VIEC)
    h = random.choice(list(range(7, 22)))
    m = random.choice([0, 0, 15, 30, 30, 45])
    gio, gio_dung = gio_noi(h, m)
    d, mo, y = random.randint(1, 28), random.randint(1, 12), random.choice([2026, 2027])
    ngay, ngay_dung = ngay_noi(d, mo, y)
    mau = random.choice(MAU)
    cau = mau.format(viec=viec, viec2=viec.split()[0] + " cùng nhau", nguoi=nguoi, Nguoi=nguoi[0].upper() + nguoi[1:],
                     gio=gio, ngay=ngay, Ngay=ngay[0].upper() + ngay[1:], noi=noi)
    dap = f"NGÀY: {ngay_dung}\nGIỜ: {gio_dung}\nĐỊA ĐIỂM: {noi}\nNGƯỜI: {nguoi}"
    return cau, dap


def main(n=400, seed=13):
    random.seed(seed)
    seen, rows = set(), []
    while len(rows) < n:
        cau, dap = mot_mau()
        if cau in seen:
            continue
        seen.add(cau)
        rows.append((cau, dap))
    random.shuffle(rows)
    splits = {"train": rows[:300], "valid": rows[300:350], "test": rows[350:400]}
    for fmt in ("mlx", "trl"):
        os.makedirs(f"data/{fmt}", exist_ok=True)
    for name, part in splits.items():
        with open(f"data/mlx/{name}.jsonl", "w", encoding="utf-8") as f1, \
             open(f"data/trl/{name}.jsonl", "w", encoding="utf-8") as f2:
            for i, (cau, dap) in enumerate(part):
                prompt = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": cau}]
                comp = [{"role": "assistant", "content": dap}]
                f1.write(json.dumps({"messages": prompt + comp}, ensure_ascii=False) + "\n")
                f2.write(json.dumps({"id": f"{name}-{i:03d}", "prompt": prompt, "completion": comp},
                                    ensure_ascii=False) + "\n")
        print(f"{name:5s}: {len(part)} mau -> data/mlx/{name}.jsonl, data/trl/{name}.jsonl")
    trung = {c for c, _ in splits["test"]} & {c for c, _ in splits["train"]}
    print("cau test trung voi train:", len(trung))
    print("vi du:\n ", splits["train"][0][0], "\n ", splits["train"][0][1].replace("\n", " | "))
    print("  ", splits["test"][0][0], "\n  ", splits["test"][0][1].replace("\n", " | "))


if __name__ == "__main__":
    main()
```

Chạy: `python make_data.py`. Kết quả thật trên máy soạn bài (Python 3.13; cùng `seed=13` thì máy bạn ra đúng các câu này):

```bash
train: 300 mau -> data/mlx/train.jsonl, data/trl/train.jsonl
valid: 50 mau -> data/mlx/valid.jsonl, data/trl/valid.jsonl
test : 50 mau -> data/mlx/test.jsonl, data/trl/test.jsonl
cau test trung voi train: 0
vi du:
  Tại quán phở Thìn, 5 giờ chiều ngày 11/5/2026: ký hợp đồng với chị Hương.
  NGÀY: 11/05/2026 | GIỜ: 17:00 | ĐỊA ĐIỂM: quán phở Thìn | NGƯỜI: chị Hương
   Tại trường THPT Chu Văn An, 21h30 ngày 11 tháng 10 năm 2027: phỏng vấn với chị Hương.
   NGÀY: 11/10/2027 | GIỜ: 21:30 | ĐỊA ĐIỂM: trường THPT Chu Văn An | NGƯỜI: chị Hương
```

Một dòng của `data/trl/test.jsonl` (dòng `test-001`):

```json
{"id": "test-001", "prompt": [{"role": "system", "content": "Bạn trích lịch hẹn từ câu của người dùng. Trả lời đúng 4 dòng, không thêm gì khác:\nNGÀY: dd/mm/yyyy\nGIỜ: hh:mm\nĐỊA ĐIỂM: ...\nNGƯỜI: ..."}, {"role": "user", "content": "Ghi giúp: hôm 12/4/2026 lúc 8 giờ rưỡi tối họp với anh Hải tại quán cà phê Cộng."}], "completion": [{"role": "assistant", "content": "NGÀY: 12/04/2026\nGIỜ: 20:30\nĐỊA ĐIỂM: quán cà phê Cộng\nNGƯỜI: anh Hải"}]}
```

Vì sao cần hai dạng: [LORA.md của mlx-lm](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md) cần thư mục có `train.jsonl` (bắt buộc khi `--train`), `valid.jsonl` (có thì in val loss), `test.jsonl` (bắt buộc khi `--test`), mỗi mẫu một dòng, và tự nhận dạng `chat` khi có khóa `messages`. Với TRL, dạng prompt/completion cho phép che loss phần prompt mà không cần sửa chat template (Bước 5 giải thích).

Tự kiểm tra:

- `wc -l data/*/*.jsonl` ra 300, 50, 50 cho mỗi thư mục.
- Mở 5 dòng ngẫu nhiên của `train.jsonl`, tự đổi giờ nói ra giờ 24h và so với đáp án. Đây là lần duy nhất bạn kiểm nhãn bằng tay; nhãn sai thì model học sai.

### Bước 2 — Đếm tham số LoRA từ config

Mục tiêu: biết trước số tham số sẽ train, để đối chiếu với con số công cụ in ra.

LoRA giữ W đóng băng và học thêm B (d\_out × r) và A (r × d\_in). Mỗi Linear thêm r × (d\_in + d\_out) tham số. Script dùng lại `dem_tham_so` của `bandwidth.py`.

```python
# count_lora.py — đếm tham số LoRA từ config, không cần torch: mỗi Linear d_in -> d_out thêm r * (d_in + d_out)
# python count_lora.py                         # config Qwen2.5-1.5B gõ sẵn
# python count_lora.py --config config.json    # config thật
import argparse
import json

from bandwidth import QWEN25_15B, dem_tham_so


def linear_shapes(c):
    d, h = c["hidden_size"], c["intermediate_size"]
    kv = c["num_key_value_heads"] * (d // c["num_attention_heads"])
    return {"q_proj": (d, d), "k_proj": (d, kv), "v_proj": (d, kv), "o_proj": (d, d),
            "gate_proj": (d, h), "up_proj": (d, h), "down_proj": (h, d)}


def lora_params(c, r, modules, n_layers=None):
    shapes = linear_shapes(c)
    L = n_layers or c["num_hidden_layers"]
    return L * sum(r * (shapes[m][0] + shapes[m][1]) for m in modules)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=None)
    args = ap.parse_args()
    cfg = json.load(open(args.config)) if args.config else QWEN25_15B
    N = dem_tham_so(cfg)[0]
    ALL = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]
    cases = [("r=8, q_proj + v_proj, 28 lop", 8, ["q_proj", "v_proj"], None),
             ("r=8, 7 Linear, 16 lop cuoi", 8, ALL, 16),
             ("r=16, 7 Linear, 28 lop (PC)", 16, ALL, None),
             ("r=64, 7 Linear, 28 lop", 64, ALL, None)]
    for ten, r, mods, L in cases:
        p = lora_params(cfg, r, mods, L)
        print(f"{ten:32s} {p:12,d} tham so = {100 * p / N:5.2f}% cua {N:,} | "
              f"adapter bf16 {p * 2 / 2**20:6.1f} MiB | fp32 + Adam (4+4+4+4 byte) {p * 16 / 2**20:7.1f} MiB")
    s = linear_shapes(cfg)
    print("mot lop, r=16:", {m: 16 * (a + b) for m, (a, b) in s.items()})
```

Chạy: `python count_lora.py`. Kết quả thật:

```bash
r=8, q_proj + v_proj, 28 lop        1,089,536 tham so =  0.07% cua 1,543,714,304 | adapter bf16    2.1 MiB | fp32 + Adam (4+4+4+4 byte)    16.6 MiB
r=8, 7 Linear, 16 lop cuoi          5,275,648 tham so =  0.34% cua 1,543,714,304 | adapter bf16   10.1 MiB | fp32 + Adam (4+4+4+4 byte)    80.5 MiB
r=16, 7 Linear, 28 lop (PC)        18,464,768 tham so =  1.20% cua 1,543,714,304 | adapter bf16   35.2 MiB | fp32 + Adam (4+4+4+4 byte)   281.8 MiB
r=64, 7 Linear, 28 lop             73,859,072 tham so =  4.78% cua 1,543,714,304 | adapter bf16  140.9 MiB | fp32 + Adam (4+4+4+4 byte)  1127.0 MiB
mot lop, r=16: {'q_proj': 49152, 'k_proj': 28672, 'v_proj': 28672, 'o_proj': 49152, 'gate_proj': 167936, 'up_proj': 167936, 'down_proj': 167936}
```

Cách đọc:

- Dòng thứ ba là cấu hình PC ở Bước 5 (`r=16`, `target_modules="all-linear"`). `print_trainable_parameters()` của PEFT phải in đúng 18.464.768. Theo [tài liệu PEFT](https://huggingface.co/docs/peft/v0.17.0/en/package_reference/lora), `"all-linear"` chọn mọi Linear trừ lớp output, nên lm\_head không có adapter.
- Dòng thứ hai là một giả định cho Mac: `--num-layers` mặc định là 16 theo LORA.md, và [một file adapter\_config.json do mlx-lm ghi](https://huggingface.co/venier/emails/blob/main/adapter_config.json) có `"rank": 8, "scale": 20.0`. Module nào được gắn adapter thì bài chưa kiểm được. So với số tham số train được mà `mlx_lm.lora` in lúc bắt đầu, rồi ghi vào README dòng nào khớp.
- Cột cuối là bộ nhớ cho adapter khi train (trọng số fp32, gradient, hai mômen Adam). Ngay cả r = 64 cũng chỉ cỡ 1,1 GiB, trong khi full fine-tune 1,54 tỷ tham số theo cách đếm này cần 1,54 × 10⁹ × 16 byte ≈ 23 GiB.

Tự kiểm tra:

- Tính tay `q_proj` một lớp với r = 16: 16 × (1536 + 1536) = 49.152. `k_proj`: 16 × (1536 + 256) = 28.672, vì GQA chỉ có 2 head KV × 128.
- Giải thích vì sao ba Linear của MLP chiếm 76% số tham số LoRA mỗi lớp (503.808 / 659.456).

### Bước 3 — Chấm model gốc trước khi fine-tune

Mục tiêu: có điểm "trước" trên đúng 50 câu test, cùng system prompt, để so công bằng với điểm "sau".

Script chấm làm ba việc. (1) Regex kiểm output có đúng 4 dòng theo đúng thứ tự, ngày `dd/mm/yyyy`, giờ `hh:mm` hợp lệ, không có chữ thừa. (2) Tách từng trường kể cả khi sai định dạng (cho phép `**Ngày:**`, chữ thường) và so với đáp án. (3) Ghi một file CSV để bạn chấm tay ở Bước 7.

```python
# grade.py — chấm 50 câu test: khớp định dạng bằng regex, so từng trường với đáp án, xuất file chấm tay
# python grade.py preds/truoc_mlx.jsonl preds/sau_mlx.jsonl
# python grade.py preds/sau_mlx.jsonl --tay cham_tay_sau_mlx.csv      # đọc lại cột tay_dung bạn đã điền
import argparse
import csv
import json
import re
import unicodedata

DINH_DANG = re.compile(r"^NGÀY: (\d{2})/(\d{2})/(\d{4})\nGIỜ: ([01]\d|2[0-3]):([0-5]\d)\nĐỊA ĐIỂM: (.+)\nNGƯỜI: (.+)$")
TRUONG = ["NGÀY", "GIỜ", "ĐỊA ĐIỂM", "NGƯỜI"]


def chuan(s):
    s = unicodedata.normalize("NFC", s).strip()
    s = re.sub(r"<\|im_end\|>|<\|endoftext\|>", "", s).strip()   # token kết thúc đôi khi bị in ra
    return s


def tach(s):
    """Lấy giá trị từng trường kể cả khi sai định dạng (để chấm từng trường)."""
    out = {}
    for t in TRUONG:
        m = re.search(rf"^\s*\**{t}\**\s*:\s*(.+?)\s*$", s, flags=re.M | re.I)
        out[t] = m.group(1).strip(" .*") if m else None
    return out


def cham(gold_path, pred_path):
    gold = {}
    for line in open(gold_path, encoding="utf-8"):
        r = json.loads(line)
        gold[r["id"]] = (r["prompt"][-1]["content"], r["completion"][0]["content"])
    preds = {}
    for line in open(pred_path, encoding="utf-8"):
        r = json.loads(line)
        preds[r["id"]] = chuan(r["pred"])
    assert set(preds) == set(gold), f"thieu {len(set(gold) - set(preds))} cau, thua {len(set(preds) - set(gold))}"
    rows, dem = [], {"dinh_dang": 0, "dung_het": 0, **{t: 0 for t in TRUONG}}
    for i, (cau, dap) in sorted(gold.items()):
        p = preds[i]
        ok_fmt = bool(DINH_DANG.match(p))
        g, q = tach(dap), tach(p)
        dung = {t: q[t] is not None and q[t].lower() == g[t].lower() for t in TRUONG}
        dem["dinh_dang"] += ok_fmt
        dem["dung_het"] += ok_fmt and all(dung.values())
        for t in TRUONG:
            dem[t] += dung[t]
        rows.append({"id": i, "cau": cau, "dap_an": dap.replace("\n", " | "), "du_doan": p.replace("\n", " | "),
                     "dinh_dang": int(ok_fmt), **{f"dung_{t}": int(dung[t]) for t in TRUONG}, "tay_dung": ""})
    return dem, rows, len(gold)


ap = argparse.ArgumentParser()
ap.add_argument("preds", nargs="+")
ap.add_argument("--gold", default="data/trl/test.jsonl")
ap.add_argument("--tay", default=None, help="file CSV đã điền cột tay_dung (1/0)")
args = ap.parse_args()

print(f"{'file':28s} | dinh dang | dung ca 4 | NGAY | GIO | DIA DIEM | NGUOI")
for path in args.preds:
    dem, rows, n = cham(args.gold, path)
    pct = lambda k: f"{dem[k]:2d}/{n} ({100 * dem[k] / n:3.0f}%)"
    print(f"{path[-28:]:28s} | {pct('dinh_dang')} | {pct('dung_het')} | "
          + " | ".join(f"{dem[t]:2d}" for t in TRUONG))
    out = "cham_tay_" + path.split("/")[-1].replace(".jsonl", ".csv")
    if not args.tay:
        with open(out, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        print(f"   -> {out}: dien cot tay_dung = 1/0 cho 10 cau dau (xem Buoc 7)")

if args.tay:
    r = [x for x in csv.DictReader(open(args.tay, encoding="utf-8")) if x["tay_dung"].strip() in ("0", "1")]
    tay = sum(int(x["tay_dung"]) for x in r)
    may = sum(int(x["dinh_dang"]) and all(int(x[f"dung_{t}"]) for t in TRUONG) for x in r)
    lech = sum(int(x["tay_dung"]) != (int(x["dinh_dang"]) and all(int(x[f"dung_{t}"]) for t in TRUONG)) for x in r)
    print(f"cham tay {len(r)} cau: nguoi cham dung {tay}, may cham dung {may}, khac nhau {lech} cau")
```

Script đã chạy thật trên hai file dự đoán giả do máy soạn bài tự tạo từ đáp án. `gia_truoc` viết sai kiểu (`**Ngày:**`, "Cuộc hẹn của bạn: …" trên một dòng). `gia_sau` đúng kiểu nhưng cố ý sai trường NGƯỜI ở 5 câu và còn dính `<|im_end|>`. Đây không phải điểm của model nào:

```bash
file                         | dinh dang | dung ca 4 | NGAY | GIO | DIA DIEM | NGUOI
preds/gia_truoc.jsonl        |  0/50 (  0%) |  0/50 (  0%) | 33 | 33 | 33 | 33
   -> cham_tay_gia_truoc.csv: dien cot tay_dung = 1/0 cho 10 cau dau (xem Buoc 7)
preds/gia_sau.jsonl          | 50/50 (100%) | 45/50 ( 90%) | 50 | 50 | 50 | 45
   -> cham_tay_gia_sau.csv: dien cot tay_dung = 1/0 cho 10 cau dau (xem Buoc 7)
```

Dòng đầu cho thấy vì sao cần cả hai thước đo: model có thể trích đúng nội dung (33 câu đúng từng trường) mà vẫn 0% đúng định dạng. Giờ bạn sinh dự đoán thật của model gốc:

**Mac** (`predict_mlx.py`):

```python
# predict_mlx.py — Mac: sinh câu trả lời cho 50 câu test, ghi preds/<ten>.jsonl
# python predict_mlx.py --model mlx-community/Qwen2.5-1.5B-Instruct-4bit --out preds/truoc_mlx.jsonl
# python predict_mlx.py --model fused_model --out preds/sau_mlx.jsonl
import argparse
import json
import os
import time

from mlx_lm import generate, load

ap = argparse.ArgumentParser()
ap.add_argument("--model", required=True)
ap.add_argument("--test", default="data/trl/test.jsonl")
ap.add_argument("--out", required=True)
args = ap.parse_args()

model, tok = load(args.model)
os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
t0 = time.perf_counter()
with open(args.out, "w", encoding="utf-8") as f:
    for line in open(args.test, encoding="utf-8"):
        r = json.loads(line)
        prompt = tok.apply_chat_template(r["prompt"], tokenize=False, add_generation_prompt=True)
        out = generate(model, tok, prompt=prompt, max_tokens=64, verbose=False)   # tham lam (mặc định)
        f.write(json.dumps({"id": r["id"], "pred": out}, ensure_ascii=False) + "\n")
        print(r["id"], "|", out.replace("\n", " | ")[:100])
print(f"xong 50 cau trong {time.perf_counter() - t0:.0f} s -> {args.out}")
```

**PC** (`predict_hf.py`, nạp model ở nf4 như lúc train ở Bước 5):

```python
# predict_hf.py — PC: sinh câu trả lời cho 50 câu test bằng transformers (+ adapter PEFT nếu có)
# python predict_hf.py --out preds/truoc_pc.jsonl
# python predict_hf.py --adapter out_qlora/adapter --out preds/sau_pc.jsonl
import argparse
import json
import os
import time

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

ap = argparse.ArgumentParser()
ap.add_argument("--base", default="Qwen/Qwen2.5-1.5B-Instruct")
ap.add_argument("--adapter", default=None)
ap.add_argument("--no4bit", action="store_true", help="nạp bf16 thay vì nf4 (3,1 GB, vẫn vừa 8 GB)")
ap.add_argument("--test", default="data/trl/test.jsonl")
ap.add_argument("--out", required=True)
args = ap.parse_args()

tok = AutoTokenizer.from_pretrained(args.base)
kw = {"dtype": torch.bfloat16, "device_map": {"": 0}}
if not args.no4bit:
    kw["quantization_config"] = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                                   bnb_4bit_compute_dtype=torch.bfloat16,
                                                   bnb_4bit_use_double_quant=True)
model = AutoModelForCausalLM.from_pretrained(args.base, **kw)
if args.adapter:
    from peft import PeftModel
    model = PeftModel.from_pretrained(model, args.adapter)
model.eval()

os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
t0 = time.perf_counter()
with open(args.out, "w", encoding="utf-8") as f:
    for line in open(args.test, encoding="utf-8"):
        r = json.loads(line)
        text = tok.apply_chat_template(r["prompt"], tokenize=False, add_generation_prompt=True)
        ids = tok(text, return_tensors="pt").to(model.device)
        with torch.no_grad():
            out = model.generate(**ids, max_new_tokens=64, do_sample=False)
        pred = tok.decode(out[0, ids["input_ids"].shape[1]:], skip_special_tokens=True)
        f.write(json.dumps({"id": r["id"], "pred": pred}, ensure_ascii=False) + "\n")
        print(r["id"], "|", pred.replace("\n", " | ")[:100])
print(f"xong 50 cau trong {time.perf_counter() - t0:.0f} s -> {args.out}")
```

```bash
# Mac
python predict_mlx.py --model mlx-community/Qwen2.5-1.5B-Instruct-4bit --out preds/truoc_mlx.jsonl
python grade.py preds/truoc_mlx.jsonl
# PC
python predict_hf.py --out preds/truoc_pc.jsonl
python grade.py preds/truoc_pc.jsonl
```

Hai script chưa chạy được trên máy soạn bài; đã qua `py_compile`. `generate` của mlx-lm mặc định lấy mẫu tham lam; `do_sample=False` của transformers cũng là tham lam, nên chạy lại ra cùng kết quả. Kết quả kỳ vọng (ước lượng): model gốc đã là Instruct và có system prompt mô tả định dạng, nên đúng định dạng ở một phần câu. Trường GIỜ hay sai nhất ("8 giờ rưỡi tối" → 20:30), và hay có chữ thừa trước hoặc sau 4 dòng.

Tự kiểm tra:

- `preds/truoc_*.jsonl` có đúng 50 dòng; `grade.py` không báo `thieu`.
- Mở `cham_tay_truoc_*.csv`, tìm một câu `dinh_dang = 0` nhưng cả 4 cột `dung_*` bằng 1. Model sai ở đâu?

### Bước 4 — Mac: LoRA bằng mlx\_lm.lora

Mục tiêu: train adapter LoRA trên model 4 bit, đọc được train loss và val loss, rồi gộp adapter vào model.

Theo [LORA.md](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md), train trên model đã lượng tử hoá chính là QLoRA của mlx-lm. `--mask-prompt` chỉ tính loss trên phần trả lời, hỗ trợ dữ liệu `chat`. `--batch-size` mặc định 4, `--num-layers` mặc định 16, `--adapter-path` mặc định `adapters/`.

```bash
mlx_lm.lora --model mlx-community/Qwen2.5-1.5B-Instruct-4bit --train --data data/mlx \
  --iters 300 --batch-size 4 --num-layers 16 --learning-rate 1e-4 \
  --steps-per-report 10 --steps-per-eval 50 --mask-prompt --adapter-path adapters
```

300 bước × 4 mẫu = 1.200 mẫu, tức 4 epoch trên 300 mẫu train. `--learning-rate 1e-4` cao hơn giá trị 1e-05 ghi trong file adapter\_config.json mẫu ở trên, theo lời khuyên chung của [tài liệu TRL](https://huggingface.co/docs/trl/v1.16.0/sft_trainer): train adapter thường dùng learning rate khoảng 1e-4. Trong lúc chạy, lệnh in số tham số train được (so với Bước 2), train loss mỗi 10 bước và val loss mỗi 50 bước; chép các dòng đó vào README.

Sau khi train xong:

```bash
ls adapters/                                    # adapters.safetensors, adapter_config.json, các checkpoint
mlx_lm.lora --model mlx-community/Qwen2.5-1.5B-Instruct-4bit --adapter-path adapters --data data/mlx --test
mlx_lm.generate --model mlx-community/Qwen2.5-1.5B-Instruct-4bit --adapter-path adapters \
  --prompt "Nhắc tôi gặp anh Minh lúc 3 giờ chiều ngày 2/11/2026 tại Hồ Gươm."
mlx_lm.fuse --model mlx-community/Qwen2.5-1.5B-Instruct-4bit     # đọc adapters/, ghi fused_model/
python predict_mlx.py --model fused_model --out preds/sau_mlx.jsonl
```

`--test` tính loss và perplexity trên `test.jsonl`. Lệnh `generate` thử một câu mới không có system prompt: model chỉ thấy định dạng này khi có system prompt lúc train, nên output lúc này cho biết nó đã gắn định dạng với loại câu hỏi hay với system prompt. `mlx_lm.fuse` mặc định đọc `adapters/` và ghi `fused_model/` (LORA.md); `predict_mlx.py` nạp thư mục đó như một model thường.

Kết quả kỳ vọng (ước lượng): train loss giảm nhanh trong 50 bước đầu rồi nằm dưới 0,1, vì đáp án rất đều. Val loss cũng giảm và không cách train loss nhiều. Thời gian trên M3 cỡ vài phút đến mười lăm phút. `adapters.safetensors` cỡ vài đến hai chục MB.

Tự kiểm tra:

- Số tham số train được mà lệnh in ra khớp một dòng của `count_lora.py`, hoặc bạn giải thích được vì sao không khớp (rank khác, module khác). Xem `adapter_config.json` để biết rank thật.
- Val loss cuối nhỏ hơn val loss ở bước đầu tiên.
- Chạy lại lệnh train một lần không có `--mask-prompt`, 100 bước, vào `--adapter-path adapters_nomask`. Train loss lúc đầu khác hẳn, vì giờ nó cộng cả loss trên system prompt và câu của người dùng.

### Bước 5 — PC: QLoRA bằng transformers + PEFT + bitsandbytes + TRL

Mục tiêu: train cùng nhiệm vụ trên RTX 5060, với model gốc nằm ở 4 bit NF4 và chỉ adapter LoRA được cập nhật.

Bốn mảnh ghép lại như sau. `BitsAndBytesConfig` nạp trọng số Linear ở NF4, phép nhân chạy bf16. `LoraConfig` gắn adapter r = 16 lên cả 7 Linear mỗi lớp. `SFTConfig` giữ siêu tham số. `SFTTrainer` nhận model, dữ liệu, tokenizer (`processing_class`) và `peft_config`, tự bọc model thành model PEFT.

Che loss phần prompt: theo [tài liệu TRL v1.16.0](https://huggingface.co/docs/trl/v1.16.0/sft_trainer), `completion_only_loss` mặc định `None`, nghĩa là với dữ liệu prompt/completion thì loss chỉ tính trên completion. Cách còn lại là `assistant_only_loss=True` với dữ liệu `messages`, nhưng cách đó cần chat template có `{% generation %}` và `{% endgeneration %}`. Trang TRL chỉ nói TRL tự vá template cho "các họ model đã biết (ví dụ Qwen3)" và không nêu Qwen2.5. Vì vậy bài dùng dữ liệu prompt/completion trong `data/trl/`. Một luồng trên [diễn đàn HF](https://discuss.huggingface.co/t/deprecation-of-assistant-only-loss/175041) (4/2026) hỏi `assistant_only_loss` có bị bỏ không; câu trả lời là vẫn còn, thứ đã bị bỏ là lớp cũ `DataCollatorForCompletionOnlyLM`. Nếu bạn thấy hướng dẫn cũ dùng lớp đó, đừng chép.

```python
# qlora_train.py — PC RTX 5060: QLoRA = model gốc nf4 (đóng băng) + adapter LoRA bf16, train bằng TRL SFTTrainer
# python qlora_train.py                 # 300 mẫu, 3 epoch, khoảng 113 bước
# python qlora_train.py --dry_run       # chỉ nạp, in số tham số và một mẫu đã token hoá, không train
import argparse

import torch
from datasets import load_dataset
from peft import LoraConfig
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
from trl import SFTConfig, SFTTrainer

ap = argparse.ArgumentParser()
ap.add_argument("--base", default="Qwen/Qwen2.5-1.5B-Instruct")
ap.add_argument("--r", type=int, default=16)
ap.add_argument("--epochs", type=float, default=3)
ap.add_argument("--lr", type=float, default=2e-4)
ap.add_argument("--out", default="out_qlora")
ap.add_argument("--dry_run", action="store_true")
args = ap.parse_args()

# 1) model gốc ở 4 bit NF4; phép nhân vẫn chạy bf16 sau khi giải lượng tử từng khối
bnb = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                         bnb_4bit_compute_dtype=torch.bfloat16, bnb_4bit_use_double_quant=True)
tok = AutoTokenizer.from_pretrained(args.base)
model = AutoModelForCausalLM.from_pretrained(args.base, quantization_config=bnb, dtype=torch.bfloat16,
                                             device_map={"": 0})
print(f"model 4 bit chiem {model.get_memory_footprint() / 2**30:.2f} GiB")

# 2) dữ liệu prompt/completion dạng hội thoại -> TRL chỉ tính loss trên completion
ds = load_dataset("json", data_files={"train": "data/trl/train.jsonl", "validation": "data/trl/valid.jsonl"})
ds = ds.remove_columns("id")

# 3) LoRA trên cả 7 Linear của mỗi lớp (q, k, v, o, gate, up, down); lm_head không gắn
peft_config = LoraConfig(r=args.r, lora_alpha=2 * args.r, lora_dropout=0.05,
                         target_modules="all-linear", bias="none", task_type="CAUSAL_LM")

cfg = SFTConfig(
    output_dir=args.out,
    num_train_epochs=args.epochs,
    per_device_train_batch_size=8,
    gradient_accumulation_steps=1,
    learning_rate=args.lr,
    lr_scheduler_type="cosine",
    warmup_steps=5,
    logging_steps=5,
    eval_strategy="steps",
    eval_steps=20,
    save_strategy="no",
    max_length=256,
    completion_only_loss=True,      # mặc định đã là True với prompt/completion; ghi rõ cho dễ đọc
    bf16=True,
    gradient_checkpointing=True,
    report_to="none",
    seed=0,
)
trainer = SFTTrainer(model=model, args=cfg, train_dataset=ds["train"], eval_dataset=ds["validation"],
                     processing_class=tok, peft_config=peft_config)
trainer.model.print_trainable_parameters()

row = trainer.train_dataset[0]
print("cac cot sau khi token hoa:", list(row.keys()))
if "completion_mask" in row:
    m = row["completion_mask"]
    print(f"mau 0: {len(row['input_ids'])} token, tinh loss tren {sum(m)} token (phan tra loi)")
    print("phan duoc tinh loss:", repr(tok.decode([t for t, k in zip(row["input_ids"], m) if k])))

if args.dry_run:
    raise SystemExit("dry run: dung truoc khi train")
trainer.train()
print("eval cuoi:", trainer.evaluate())
trainer.save_model(f"{args.out}/adapter")       # chỉ lưu adapter LoRA (vài chục MB)
print("da luu", f"{args.out}/adapter", "| VRAM dinh:", f"{torch.cuda.max_memory_allocated() / 2**30:.2f} GiB")
```

Những tên tham số đã đối chiếu tài liệu: `max_length` (mặc định 1024), `completion_only_loss`, `gradient_checkpointing` (SFTConfig mặc định `True`), `bf16`, `learning_rate` (SFTConfig mặc định 2e-5) theo TRL v1.16.0; `r`, `lora_alpha`, `lora_dropout`, `target_modules="all-linear"`, `bias` theo PEFT v0.17.0, với hệ số scale = `lora_alpha / r` = 2. Truyền `dtype=` cho `from_pretrained` là cách của transformers v5 mà trang TRL dùng. Các tên còn lại (`BitsAndBytesConfig(load_in_4bit, bnb_4bit_quant_type, bnb_4bit_compute_dtype, bnb_4bit_use_double_quant)`, `eval_strategy`, `warmup_steps`) là API lâu năm của transformers nhưng chưa mở trang kiểm trong lúc soạn. Bài tự nạp model 4 bit rồi đưa vào `SFTTrainer`, thay vì dùng tham số `quantization_config` của chính `SFTTrainer` (có trong v1.16.0), để chạy được cả trên bản TRL cũ hơn.

Chạy thử trước, rồi train:

```bash
python qlora_train.py --dry_run
python qlora_train.py 2>&1 | tee qlora_log.txt
```

Kết quả kỳ vọng của `--dry_run`: `print_trainable_parameters` in `trainable params: 18,464,768`, khớp Bước 2. Nếu TRL tạo cột `completion_mask`, script in số token được tính loss và đoạn chữ tương ứng, phải là 4 dòng đáp án cộng `<|im_end|>`. Nếu bản TRL của bạn đặt tên cột khác, dòng "cac cot sau khi token hoa" cho biết tên đó; ghi vào README.

Kết quả kỳ vọng khi train (ước lượng): 300 mẫu / batch 8 = 38 bước mỗi epoch, 3 epoch cỡ 113–114 bước. Model 4 bit chiếm cỡ 1–1,5 GiB (embedding giữ bf16), VRAM đỉnh vài GiB, vừa 8 GB. Loss giảm nhanh và xuống dưới 0,1; eval loss ở bước 20, 40, … cũng giảm. Thời gian cỡ vài phút.

Tự kiểm tra:

- `trainable params` đúng 18.464.768; tỉ lệ phần trăm PEFT in ra có thể khác 1,20% của Bước 2, vì mẫu số đếm tham số đã lượng tử hoá theo cách của nó. Giải thích con số bạn thấy.
- `out_qlora/adapter/` có file adapter và `adapter_config.json` ghi `r: 16`, `lora_alpha: 32`.

### Bước 6 — Chạy lại 50 câu test với adapter

Mục tiêu: có file dự đoán "sau", sinh cùng cách với file "trước" ở Bước 3; chỉ khác là có adapter.

```bash
# Mac (đã fuse ở Bước 4)
python predict_mlx.py --model fused_model --out preds/sau_mlx.jsonl
# PC
python predict_hf.py --adapter out_qlora/adapter --out preds/sau_pc.jsonl
```

PC nạp model gốc ở NF4 như lúc train rồi đặt adapter lên bằng `PeftModel.from_pretrained`. Adapter học trên model đã lượng tử hoá, nên dùng cùng dạng lúc sinh là khớp nhất. Thêm `--no4bit` nếu muốn so với cách đặt adapter lên model bf16.

Kết quả kỳ vọng (ước lượng): gần như mọi dòng in ra đúng 4 trường, ngăn bởi `|`. 50 câu chạy nhanh hơn Bước 3 vì câu trả lời ngắn và dừng đúng chỗ.

Tự kiểm tra:

- Cả hai file `preds/sau_*.jsonl` có 50 dòng, `id` trùng với file `truoc_*`.

### Bước 7 — Chấm tự động và chấm tay

Mục tiêu: bảng trước/sau cho mỗi máy, và một lần kiểm tra xem máy chấm có đáng tin không.

```bash
python grade.py preds/truoc_mlx.jsonl preds/sau_mlx.jsonl     # Mac
python grade.py preds/truoc_pc.jsonl preds/sau_pc.jsonl       # PC
```

Chấm tay: mở `cham_tay_sau_mlx.csv` (hoặc `cham_tay_sau_pc.csv`) bằng bảng tính. Với 10 câu đầu, đọc cột `cau` và cột `du_doan`, không nhìn cột `dap_an`. Điền `tay_dung` = 1 nếu bạn thấy câu trả lời dùng được ngay cho lịch, 0 nếu không. Làm tương tự với file `truoc`. Sau đó:

```bash
python grade.py preds/sau_mlx.jsonl --tay cham_tay_sau_mlx.csv
python grade.py preds/truoc_mlx.jsonl --tay cham_tay_truoc_mlx.csv
```

Phần đọc cột `tay_dung` đã chạy thật trên file giả `gia_sau` (điền 0 cho câu đầu, 1 cho 9 câu sau) và in: `cham tay 10 cau: nguoi cham dung 9, may cham dung 9, khac nhau 0 cau`. Số "khác nhau" của bạn khác 0 là bình thường: người chấm có thể chấp nhận một câu có thêm dòng "Đây là lịch hẹn của bạn:" hoặc giờ viết "5:00" thay vì "05:00" (regex định dạng của grade.py đánh trượt cả hai), còn máy chấm có thể bỏ qua một giờ sai nhưng đúng định dạng nếu đáp án cũng sai. Mỗi câu lệch, ghi vào README ai đúng và vì sao.

Tự kiểm tra:

- Đúng định dạng sau fine-tune cao hơn trước. Nếu không, xem bảng "Nếu bị kẹt" trước khi train lại.
- Tìm trong `cham_tay_sau_*.csv` một câu còn sai và gọi tên lỗi: giờ chiều/tối, ngày "mùng", hay tên địa điểm bị cắt.

### Bước 8 — README

Mục tiêu: thêm mục Lab 10 vào `README.md`. Mọi `___` là số của bạn; cột của máy bạn không có thì ghi "không làm".

```markdown
# Tuần 13 — Lab 10: LoRA và QLoRA

## Môi trường
- Mac: mlx-lm ___ | PC: torch ___ (CUDA ___), transformers ___, peft ___, trl ___, bitsandbytes ___
- PC chạy trên: Windows / WSL2 / Linux: ___

## Dữ liệu
- 300 / 50 / 50 mẫu, seed 13; câu test trùng train: ___
- 5 nhãn đã kiểm tay: ___ đúng / 5

## Tham số LoRA
| Máy | rank | module | số lớp | Tham số train được (công cụ in) | count_lora.py |
| --- | --- | --- | --- | --- | --- |
| Mac | ___ | ___ | 16 | ___ | ___ |
| PC | 16 | all-linear | 28 | ___ | 18.464.768 |

## Train
| Máy | Bước | Loss đầu | Loss cuối | Val loss cuối | Thời gian | Bộ nhớ đỉnh |
| --- | --- | --- | --- | --- | --- | --- |
| Mac mlx_lm.lora | 300 | ___ | ___ | ___ | ___ | ___ |
| PC QLoRA | ___ | ___ | ___ | ___ | ___ | ___ |
- mlx --test: loss ___, ppl ___

## Chấm 50 câu test
| Máy | Lúc | Đúng định dạng | Đúng cả 4 trường | NGÀY | GIỜ | ĐỊA ĐIỂM | NGƯỜI |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Mac | trước | ___/50 | ___/50 | ___ | ___ | ___ | ___ |
| Mac | sau | ___/50 | ___/50 | ___ | ___ | ___ | ___ |
| PC | trước | ___/50 | ___/50 | ___ | ___ | ___ | ___ |
| PC | sau | ___/50 | ___/50 | ___ | ___ | ___ | ___ |

## Chấm tay (10 câu mỗi file)
| File | Người chấm đúng | Máy chấm đúng | Khác nhau | Câu lệch và ai đúng |
| --- | --- | --- | --- | --- |
| truoc_* | ___ | ___ | ___ | ___ |
| sau_* | ___ | ___ | ___ | ___ |

## Trả lời
1. Lỗi còn lại sau fine-tune thuộc loại nào, và bạn sẽ thêm dữ liệu gì để sửa? ___
2. Không có system prompt, model sau fine-tune còn trả lời 4 dòng không (lệnh generate ở Bước 4)? Điều đó nói gì về cái model đã học? ___
3. Che loss phần prompt thay đổi gì trong log loss (thí nghiệm không `--mask-prompt`)? ___
```

Tự kiểm tra:

- `git status` có `data/`, `preds/`, `cham_tay_*.csv`, `qlora_log.txt`; không có `adapters/`, `fused_model/`, `out_qlora/`.

### Nếu bị kẹt (Lab 10)

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| `mlx_lm.lora` báo không tìm thấy `train.jsonl` | `--data` trỏ sai thư mục | `--data data/mlx` (thư mục, không phải file) |
| `unrecognized arguments: --learning-rate` (hoặc cờ khác) | Bản mlx-lm của bạn đặt tên khác | `mlx_lm.lora -h`, dùng đúng tên in ra; hoặc bỏ cờ đó và dùng mặc định |
| Mac hết bộ nhớ khi train | Batch và số lớp lớn so với RAM | Theo LORA.md: giảm `--batch-size` xuống 2 hoặc 1, giảm `--num-layers` xuống 8, thêm `--grad-checkpoint` |
| `ImportError` / `RuntimeError` khi nạp bitsandbytes trên Windows | Wheel không khớp CUDA của torch, hoặc torch dựng cho CUDA dưới 12.8 | Kiểm `torch.version.cuda` ≥ 12.8; cài lại torch bản CUDA 12.8; vẫn lỗi thì dùng WSL2 hoặc Linux (khuyến nghị của bài) |
| `no kernel image is available for execution on the device` | torch hoặc bitsandbytes không có sm\_120 | Cài bản dựng cho CUDA 12.8 trở lên (trang bitsandbytes ghi bản 11.8–12.6 chỉ đến sm90) |
| `TypeError: ... unexpected keyword argument` ở `SFTConfig` | TRL cũ hơn hoặc mới hơn v1.16.0 | Ghi phiên bản; mở trang SFTTrainer đúng phiên bản và đổi tên tham số theo đó |
| `trainable params` khác 18.464.768 | `target_modules` khác, hoặc config model khác | In `trainer.model` để xem module nào có `lora_A`; chạy `count_lora.py --config` với config thật |
| Loss train không giảm | Learning rate quá nhỏ (2e-5 mặc định của SFTConfig), hoặc loss đang tính trên cả prompt | Giữ `--lr 2e-4`; kiểm dòng "phan duoc tinh loss" của `--dry_run` |
| Sau fine-tune output lặp dòng hoặc không dừng | Không học được token kết thúc | Kiểm phần tính loss có `<\|im_end\|>`; dùng đúng chat template của model lúc sinh |
| Điểm "sau" thấp hơn "trước" | Sinh không dùng system prompt, hoặc nạp nhầm model gốc | Dùng `predict_*.py` (đọc system từ `data/trl/test.jsonl`); kiểm `--model fused_model` / `--adapter out_qlora/adapter` |
| `grade.py` báo `AssertionError: thieu ...` | File dự đoán chưa đủ 50 dòng (script dừng giữa chừng) | Chạy lại `predict_*.py` cho đến dòng "xong 50 cau" |

### Tiêu chí đạt (Lab 10)

| Bước | Tiêu chí | Ngưỡng đạt | Số khi soạn bài |
| --- | --- | --- | --- |
| 0 | Môi trường | Mac: `mlx_lm.lora -h` có đủ cờ dùng ở Bước 4; PC: bitsandbytes nạp được, CUDA ≥ 12.8 | — |
| 1 | Dữ liệu | 300 / 50 / 50, 0 câu test trùng train, 5 nhãn kiểm tay đúng | Đã chạy |
| 2 | Đếm LoRA | Tính tay được 49.152 và 28.672; số công cụ in khớp hoặc giải thích được | Đã chạy: 18.464.768 cho PC |
| 3 | Trước | `preds/truoc_*.jsonl` 50 dòng, có điểm | `grade.py` đã chạy trên file giả |
| 4 | Mac LoRA | Val loss cuối < val loss đầu; `fused_model/` sinh được | Chưa chạy (không có mlx) |
| 5 | PC QLoRA | `trainable params` 18.464.768; eval loss giảm; adapter đã lưu | Đã qua `py_compile` |
| 6 | Sau | `preds/sau_*.jsonl` 50 dòng | Đã qua `py_compile` |
| 7 | Chấm | Đúng định dạng sau ≥ 45/50 và cao hơn trước; chấm tay 2 file × 10 câu | Chưa có số thật |
| 8 | README | Không còn `___`; trả lời đủ 3 câu | — |

### Kết quả kỳ vọng (Lab 10)

Các số có chữ "ước lượng" chưa chạy trên M3 hay RTX 5060. Số còn lại đã tính bằng script.

| Số | Kỳ vọng | Nguồn |
| --- | --- | --- |
| Dữ liệu | 300 / 50 / 50, 0 câu test trùng train | `make_data.py`, đã chạy |
| Tham số LoRA PC (r 16, 7 Linear, 28 lớp) | 18.464.768 (1,20% của 1,54 tỷ); adapter bf16 35,2 MiB | `count_lora.py`, đã chạy |
| Bộ nhớ adapter khi train (fp32 + Adam) | 281,8 MiB (r 16); full fine-tune cùng cách đếm cỡ 23 GiB | `count_lora.py`, đã chạy |
| Đúng định dạng trước fine-tune | ước lượng: không chắc chắn, có thể từ vài câu đến đa số; trường GIỜ sai nhiều nhất | Model Instruct có system prompt |
| Đúng định dạng sau fine-tune | ước lượng: 48–50/50 | Đáp án rất đều, 300 mẫu, 3–4 epoch |
| Đúng cả 4 trường sau fine-tune | ước lượng: thấp hơn đúng định dạng vài câu; lỗi còn lại chủ yếu ở giờ chiều/tối | Nhiệm vụ cần đổi 12h sang 24h |
| Train loss cuối | ước lượng: dưới 0,1 ở cả hai máy | Loss chỉ tính trên 4 dòng đáp án |
| Thời gian train | ước lượng: vài phút (PC) đến mười lăm phút (M3) | 300 mẫu, câu ngắn |

## Bài tập có lời giải

Mười ba bài, xếp từ dễ đến khó: Bài 1–4 Dễ, Bài 5–10 Vừa, Bài 11–13 Khó. Làm trên giấy trước (được dùng máy tính bỏ túi), xem gợi ý sau, xem lời giải cuối cùng. Mọi con số đã được tính lại bằng Python 3.13 và NumPy 2.5 trên CPU. Máy soạn bài không có PyTorch, mlx và GPU, nên code ở đây chỉ dùng thư viện chuẩn và NumPy. Bài nào dùng số giả lập (log train, bảng chấm) đều ghi rõ trong đề; số thật là số máy bạn in ra ở Lab 9 và Lab 10.

Số chuẩn dùng trong mọi bài, lấy từ hai bài giảng và hai lab. Qwen2.5-1.5B: d = 1536, ff = 8960, L = 28, 12 head Q, 2 head KV (head\_dim 128, nên k, v ra 256 chiều), V = 151.936, embedding dùng chung với lm\_head, N = 1.543.714.304. Qwen2.5-0.5B: N = 494.032.768. Qwen2.5-7B-Instruct 7,61 tỷ, Llama-3.1-8B 8,03 tỷ. Băng thông: RTX 5060 448 GB/s (8 GB, dùng được khoảng 7,0 GiB), MacBook Air M3 100 GB/s (16 GB). Bit mỗi trọng số: Q8\_0 8,5; Q4\_K 4,5; Q4\_K\_M 4,8944 (đo trên Llama-3.1-8B); MLX 4 bit nhóm 64 là 4,5; NF4 có double quantization 4,127. File thật của Qwen2.5-1.5B-Instruct: safetensors bf16 3,09 GB; GGUF chính chủ Q8\_0 1,89 GB, Q4\_K\_M 1,12 GB; GGUF của bartowski Q8\_0 1,65 GB, Q4\_K\_M 0,99 GB.

### Bài 1 (Dễ) — Đọc header safetensors bằng code

(a) 8 byte đầu của một file `.safetensors` là `f8 00 00 00 00 00 00 00`. Header dài bao nhiêu byte, và dữ liệu tensor bắt đầu từ byte thứ mấy của file? (b) File đó chứa ba tensor theo thứ tự: `q_proj.weight` cỡ 2 × 3 ở BF16, `q_proj.bias` dài 2 ở F32, một vector `I64` dài 2. Tính `data_offsets` của từng tensor và kích thước file. (c) Viết code đọc header bằng `struct` + `json`, kiểm mỗi offset khớp số phần tử × số byte, rồi đọc tensor BF16 ra float32 bằng numpy. (d) Số 0,5 và −1,0 ở BF16 được lưu thành số `uint16` nào?

Gợi ý. 8 byte đầu là u64 little-endian, byte thấp đứng trước. Offset tính từ đầu vùng dữ liệu, tức sau 8 + N byte, không phải từ đầu file. BF16 là 2 byte cao của float32 (Bài giảng 1, mục 3).

Lời giải.

(a) Byte thấp là 0xF8 = 248, bảy byte còn lại bằng 0, nên N = 248. Dữ liệu bắt đầu ở byte 8 + 248 = 256 (đếm từ 0).

(b) `q_proj.weight`: 6 số × 2 byte = 12 byte, nằm ở \[0, 12\]. `q_proj.bias`: 2 × 4 = 8 byte, ở \[12, 20\]. Vector I64: 2 × 8 = 16 byte, ở \[20, 36\]. Vùng dữ liệu 36 byte, file = 8 + 248 + 36 = 292 byte. Muốn đọc bias thì nhảy tới byte 8 + 248 + 12 = 268 và đọc 8 byte.

(c) Code dưới đây làm đúng ba bước: đọc 8 byte ra N, đọc N byte JSON, rồi với mỗi tensor so `end − begin` với số phần tử × số byte của kiểu.

(d) 0,5 = 2⁻¹, ở float32 là 0x3F000000; giữ 2 byte cao được 0x3F00 = 16128. −1,0 là 0xBF800000, giữ 0xBF80 = 49024. Code in đúng hai số này ở đầu danh sách `uint16`.

```python
# b1_safetensors.py — đọc header một file .safetensors bằng struct + json, rồi đọc một tensor bf16 bằng numpy
import json, struct
import numpy as np

# (a) 8 byte đầu của một file: độ dài header N, u64 little-endian
dau = bytes.fromhex("f8 00 00 00 00 00 00 00")
print("(a) N =", struct.unpack("<Q", dau)[0], "byte")

# (b) tự tạo một file nhỏ có 3 tensor, trong đó 1 tensor BF16 (như file thật của Qwen)
def bf16_bytes(x):                                   # bf16 = 2 byte cao của float32
    u32 = np.asarray(x, dtype="<f4").view("<u4")
    return (u32 >> 16).astype("<u2").tobytes()

q = np.array([[0.5, -1.0, 2.0], [0.25, 3.0, -0.125]], dtype=np.float32)    # 2 x 3, BF16
qb = np.array([0.1, 0.2], dtype=np.float32)                                # bias F32
ids = np.array([151644, 151645], dtype=np.int64)                           # I64
blobs = [("model.layers.0.self_attn.q_proj.weight", "BF16", q.shape, bf16_bytes(q)),
         ("model.layers.0.self_attn.q_proj.bias", "F32", qb.shape, qb.astype("<f4").tobytes()),
         ("demo.ids", "I64", ids.shape, ids.astype("<i8").tobytes())]
header, off = {}, 0
for name, dt, shape, raw in blobs:
    header[name] = {"dtype": dt, "shape": list(shape), "data_offsets": [off, off + len(raw)]}
    off += len(raw)
h = json.dumps(header, separators=(",", ":")).encode()
h += b" " * (-len(h) % 8)
with open("b1.safetensors", "wb") as f:
    f.write(struct.pack("<Q", len(h))); f.write(h)
    for *_, raw in blobs:
        f.write(raw)

def doc_header(path):
    with open(path, "rb") as f:
        n = struct.unpack("<Q", f.read(8))[0]
        return n, json.loads(f.read(n))

BYTE = {"F32": 4, "F16": 2, "BF16": 2, "I64": 8}
n, hd = doc_header("b1.safetensors")
import os
tong = 0
for k, v in hd.items():
    if k == "__metadata__":
        continue
    b, e = v["data_offsets"]
    so = int(np.prod(v["shape"]))
    print(f"(b) {k:40s} {v['dtype']:4s} {str(v['shape']):7s} [{b:2d}, {e:2d}] = {e - b:2d} byte "
          f"= {so} so x {BYTE[v['dtype']]} byte: {e - b == so * BYTE[v['dtype']]}")
    tong += e - b
print(f"(b) N = {n}, file {os.path.getsize('b1.safetensors')} byte = 8 + {n} + {tong}")

# (c) đọc tensor BF16: 2 byte -> uint16 -> dịch trái 16 bit -> xem như float32
v = hd["model.layers.0.self_attn.q_proj.weight"]
b, e = v["data_offsets"]
with open("b1.safetensors", "rb") as f:
    f.seek(8 + n + b); raw = f.read(e - b)
u16 = np.frombuffer(raw, dtype="<u2")
w = (u16.astype("<u4") << 16).view("<f4").reshape(v["shape"])
print("(c) uint16:", u16.tolist())
print("(c) float32:", w.tolist(), "| trung ban goc:", np.array_equal(w, q))
```

Kết quả (đã chạy):

```bash
(a) N = 248 byte
(b) model.layers.0.self_attn.q_proj.weight   BF16 [2, 3]  [ 0, 12] = 12 byte = 6 so x 2 byte: True
(b) model.layers.0.self_attn.q_proj.bias     F32  [2]     [12, 20] =  8 byte = 2 so x 4 byte: True
(b) demo.ids                                 I64  [2]     [20, 36] = 16 byte = 2 so x 8 byte: True
(b) N = 248, file 292 byte = 8 + 248 + 36
(c) uint16: [16128, 49024, 16384, 16000, 16448, 48640]
(c) float32: [[0.5, -1.0, 2.0], [0.25, 3.0, -0.125]] | trung ban goc: True
```

Header của file tự tạo dài đúng 248 byte sau khi đệm, nên 8 byte đầu của nó chính là chuỗi ở câu (a). Cùng phép đọc này áp lên `model.safetensors` thật của Qwen2.5-1.5B cho biết tên từng tensor (tên mà LoRA dùng làm target modules) mà không phải nạp 3,09 GB vào RAM. Các số chọn ở đây đều biểu diễn đúng ở BF16 nên đọc lại trùng từng bit; số như 0,1 thì BF16 chỉ giữ khoảng 3 chữ số có nghĩa.

### Bài 2 (Dễ) — Kích thước file GGUF ở Q8\_0 và Q4\_K\_M

(a) Tính kích thước file theo N × bit / 8 cho Qwen2.5-1.5B (N = 1.543.714.304), Qwen2.5-7B (7,61 tỷ) và Llama-3.1-8B (8,03 tỷ), ở Q8\_0 (34 byte cho 32 trọng số), Q4\_K (144 byte cho 256) và Q4\_K\_M (4,8944 bit). Ghi cả GB và GiB. (b) Đổi bốn file thật của Qwen2.5-1.5B-Instruct (chính chủ: Q8\_0 1,89 GB, Q4\_K\_M 1,12 GB; bartowski: Q8\_0 1,65 GB, Q4\_K\_M 0,99 GB) ra bit/trọng số thật. (c) Vì sao ước lượng khớp với Llama-3.1-8B mà lệch với Qwen2.5-1.5B? (d) Bản chính chủ Q8\_0 nặng hơn ước lượng 0,25 GB. Phần dư đó có thể là gì, và kiểm bằng cách nào?

Gợi ý. Bit/trọng số = 8 × byte mỗi block / số trọng số mỗi block. 1 GiB = 2³⁰ byte ≈ 1,074 GB. Bit thật = 8 × byte file / N.

Lời giải.

(a) Q8\_0: 8 × 34 / 32 = 8,5 bit. Q4\_K: 8 × 144 / 256 = 4,5 bit. Qwen2.5-1.5B: Q8\_0 1,64 GB = 1,53 GiB; Q4\_K\_M 0,94 GB = 0,88 GiB. Qwen2.5-7B: Q8\_0 8,09 GB = 7,53 GiB; Q4\_K\_M 4,66 GB = 4,34 GiB. Llama-3.1-8B: Q8\_0 8,53 GB = 7,95 GiB; Q4\_K\_M 4,91 GB = 4,58 GiB, khớp README của llama-quantize. (Bài giảng 1 dùng N = 1,54 tỷ nên ra 1,52 GiB cho Q8\_0; ở đây dùng N đếm đủ.)

(b) Chính chủ: Q8\_0 9,79 bit, Q4\_K\_M 5,80 bit. Bartowski: Q8\_0 8,55 bit, Q4\_K\_M 5,13 bit. Cùng một model, cùng tên kiểu lượng tử, hai nhà phát hành cho hai file lệch nhau 0,13–0,24 GB.

(c) Con số 4,8944 bit được đo trên chính Llama-3.1-8B. Ở model nhỏ, embedding 233,4 triệu tham số chiếm 15% model, và `llama-quantize` giữ embedding cùng một số tensor ở kiểu nhiều bit hơn (Q6\_K, Q8\_0), nên bit trung bình vượt xa 4,9. Bài giảng 1 gặp đúng hiện tượng này với bản cùng hình dạng Qwen2.5-0.5B: Q4\_K\_M ra 6,35 bit.

(d) Một ma trận 151.936 × 1536 ở Q8\_0 nặng 0,248 GB, gần đúng phần dư 0,250 GB. Giả thuyết của Bài giảng 1: file chính chủ lưu `lm_head` thành tensor `output.weight` riêng thay vì dùng chung embedding. Bài giảng chưa mở file để kiểm; bạn kiểm bằng `GGUFReader`, xem bảng tensor có `output.weight` hay không.

```python
# b2_gguf_size.py — kích thước file GGUF = N × bit/trọng số / 8, so với file thật trên trang model
GiB = 2**30
BIT = {"Q8_0": 8 * 34 / 32, "Q4_K": 8 * 144 / 256, "Q4_K_M (do tren 8B)": 4.8944}   # GGML_QUANT_SIZES, README llama-quantize
models = {"Qwen2.5-1.5B": 1_543_714_304, "Qwen2.5-7B": 7.61e9, "Llama-3.1-8B": 8.03e9}
for m, N in models.items():
    print(f"{m:13s} " + " | ".join(f"{q} {N * b / 8 / 1e9:5.2f} GB = {N * b / 8 / GiB:5.2f} GiB" for q, b in BIT.items()))

# file thật (GB = 10^9 byte) -> bit/trọng số thật = 8 × byte / N
N = 1_543_714_304
for nguon, q, gb in [("Qwen chinh chu", "Q8_0", 1.89), ("Qwen chinh chu", "Q4_K_M", 1.12),
                     ("bartowski", "Q8_0", 1.65), ("bartowski", "Q4_K_M", 0.99)]:
    print(f"Qwen2.5-1.5B {q:6s} ({nguon:14s}): {gb:.2f} GB -> {8 * gb * 1e9 / N:5.2f} bit/trong so")
# phần dư của bản chính chủ Q8_0 so với ước lượng, so với một ma trận vocab × d ở Q8_0
du = 1.89e9 - N * 8.5 / 8
lm = 151936 * 1536 * 8.5 / 8
print(f"du {du / 1e9:.3f} GB | ma tran 151936 x 1536 o Q8_0: {lm / 1e9:.3f} GB")
```

Kết quả (đã chạy):

```bash
Qwen2.5-1.5B  Q8_0  1.64 GB =  1.53 GiB | Q4_K  0.87 GB =  0.81 GiB | Q4_K_M (do tren 8B)  0.94 GB =  0.88 GiB
Qwen2.5-7B    Q8_0  8.09 GB =  7.53 GiB | Q4_K  4.28 GB =  3.99 GiB | Q4_K_M (do tren 8B)  4.66 GB =  4.34 GiB
Llama-3.1-8B  Q8_0  8.53 GB =  7.95 GiB | Q4_K  4.52 GB =  4.21 GiB | Q4_K_M (do tren 8B)  4.91 GB =  4.58 GiB
Qwen2.5-1.5B Q8_0   (Qwen chinh chu): 1.89 GB ->  9.79 bit/trong so
Qwen2.5-1.5B Q4_K_M (Qwen chinh chu): 1.12 GB ->  5.80 bit/trong so
Qwen2.5-1.5B Q8_0   (bartowski     ): 1.65 GB ->  8.55 bit/trong so
Qwen2.5-1.5B Q4_K_M (bartowski     ): 0.99 GB ->  5.13 bit/trong so
du 0.250 GB | ma tran 151936 x 1536 o Q8_0: 0.248 GB
```

Quy tắc của Bài giảng 1 vẫn đúng: với model dưới 3B, đọc dung lượng trên trang Files. Số 7B ở trên chỉ là ước lượng; bài chưa mở trang GGUF của Qwen2.5-7B.

### Bài 3 (Dễ) — Trần token/giây cho 1,5B và 7B trên hai máy

(a) Tính trần decode của Qwen2.5-1.5B trên RTX 5060 và M3 cho năm file: bf16 (2 byte × N), Q8\_0 của bartowski (1,65 GB), Q4\_K\_M chính chủ (1,12 GB), Q4\_K\_M của bartowski (0,99 GB), MLX 4 bit (4,5 bit). (b) Làm lại cho Qwen2.5-7B (7,61 tỷ) ở bf16, Q8\_0, Q4\_K\_M (ước theo 4,8944 bit) và MLX 4 bit. Bản nào không vừa máy nào, nếu chừa 2 GiB cho KV cache và hệ điều hành như `s8_ceiling.py`? (c) Lab 9 ghi trần Q4\_K\_M là 453 và 101 tok/s, Bài giảng 1 mục 8 ghi 400 và 89 tok/s. Ai sai? (d) Giả sử bạn đo được `tg 128` = 200 tok/s trên RTX 5060 với file 0,99 GB, và 60 tok/s trên M3 với MLX 4 bit 0,87 GB. Mỗi máy đạt bao nhiêu % trần, và vì sao không gần 100%?

Gợi ý. Trần = BW / S, với S là số byte file (GB = 10⁹). % trần = tg × S / BW. Kiểm "vừa" bằng S (GiB) + 2 ≤ bộ nhớ máy. MLX chỉ chạy trên Mac.

Lời giải.

(a) bf16 3,09 GB: 145,1 và 32,4 tok/s. Q8\_0 1,65 GB: 271,5 và 60,6. Q4\_K\_M chính chủ 1,12 GB: 400,0 và 89,3. Q4\_K\_M bartowski 0,99 GB: 452,5 và 101,0. MLX 4 bit 0,87 GB: 115,2 trên M3.

(b) bf16 15,22 GB = 14,17 GiB: không vừa máy nào (14,17 + 2 > 16). Q8\_0 8,09 GB = 7,53 GiB: không vừa RTX 5060, trên M3 trần 12,4 tok/s. Q4\_K\_M ước 4,66 GB: 96,2 và 21,5 tok/s. MLX 4 bit 4,28 GB: 23,4 tok/s trên M3. Model 7B trên RTX 5060 chỉ còn đường 4 bit.

(c) Không ai sai: hai con số dùng hai file khác nhau, 1,12 GB của Qwen và 0,99 GB của bartowski. Trần tỉ lệ nghịch với số byte, nên luôn tính trần bằng đúng file bạn chạy (`bandwidth.py --file` ở Lab 9).

(d) RTX 5060: 200 × 0,99 / 448 = 44,2%. M3: 60 × 0,87 / 100 = 52,2%. Cả hai nằm trong khoảng 30–70% mà Lab 9 dự đoán. Ở model 1,5B, mỗi token chỉ đọc khoảng 1 GB, nên chi phí cố định mỗi token (gọi kernel, giải nén Q4, softmax trên 151.936 logit, đọc KV cache) chiếm phần lớn thời gian và không nhỏ đi theo file.

```python
# b3_tran.py — trần decode = BW / số byte file; '-' nếu không vừa (chừa 2 GiB như s8_ceiling.py)
GiB = 2**30
MAY = {"RTX 5060 8 GB": (448e9, 8), "M3 16 GB": (100e9, 16)}
N15, N7 = 1_543_714_304, 7.61e9
files = [("Qwen2.5-1.5B bf16", N15 * 2),
         ("Qwen2.5-1.5B Q8_0 (bartowski 1,65 GB)", 1.65e9),
         ("Qwen2.5-1.5B Q4_K_M (chinh chu 1,12 GB)", 1.12e9),
         ("Qwen2.5-1.5B Q4_K_M (bartowski 0,99 GB)", 0.99e9),
         ("Qwen2.5-1.5B MLX 4 bit (4,5 bit)", N15 * 4.5 / 8),
         ("Qwen2.5-7B bf16", N7 * 2),
         ("Qwen2.5-7B Q8_0 (8,5 bit)", N7 * 8.5 / 8),
         ("Qwen2.5-7B Q4_K_M (~4,8944 bit)", N7 * 4.8944 / 8),
         ("Qwen2.5-7B MLX 4 bit (4,5 bit)", N7 * 4.5 / 8)]
for ten, S in files:
    o = []
    for may, (bw, mem) in MAY.items():
        vua = S / GiB + 2 <= mem
        if "MLX" in ten and "RTX" in may:
            o.append("RTX: (MLX chi chay tren Mac)"); continue
        o.append(f"{may.split()[0]}: " + (f"{bw / S:6.1f}" if vua else "     -"))
    print(f"{ten:41s} {S / 1e9:6.2f} GB = {S / GiB:5.2f} GiB | " + " | ".join(o))
# % trần = tg × S / BW, với số đo GIẢ ĐỊNH (thay bằng số của bạn ở Lab 9)
for tg, S, bw, ten in [(200, 0.99e9, 448e9, "gia dinh tg128 = 200 tok/s, file 0,99 GB, RTX 5060"),
                       (60, 0.87e9, 100e9, "gia dinh 60 tok/s, MLX 4 bit 0,87 GB, M3")]:
    print(f"% tran ({ten}) = {tg * S / bw:.1%}")
```

Kết quả (đã chạy):

```bash
Qwen2.5-1.5B bf16                           3.09 GB =  2.88 GiB | RTX:  145.1 | M3:   32.4
Qwen2.5-1.5B Q8_0 (bartowski 1,65 GB)       1.65 GB =  1.54 GiB | RTX:  271.5 | M3:   60.6
Qwen2.5-1.5B Q4_K_M (chinh chu 1,12 GB)     1.12 GB =  1.04 GiB | RTX:  400.0 | M3:   89.3
Qwen2.5-1.5B Q4_K_M (bartowski 0,99 GB)     0.99 GB =  0.92 GiB | RTX:  452.5 | M3:  101.0
Qwen2.5-1.5B MLX 4 bit (4,5 bit)            0.87 GB =  0.81 GiB | RTX: (MLX chi chay tren Mac) | M3:  115.2
Qwen2.5-7B bf16                            15.22 GB = 14.17 GiB | RTX:      - | M3:      -
Qwen2.5-7B Q8_0 (8,5 bit)                   8.09 GB =  7.53 GiB | RTX:      - | M3:   12.4
Qwen2.5-7B Q4_K_M (~4,8944 bit)             4.66 GB =  4.34 GiB | RTX:   96.2 | M3:   21.5
Qwen2.5-7B MLX 4 bit (4,5 bit)              4.28 GB =  3.99 GiB | RTX: (MLX chi chay tren Mac) | M3:   23.4
% tran (gia dinh tg128 = 200 tok/s, file 0,99 GB, RTX 5060) = 44.2%
% tran (gia dinh 60 tok/s, MLX 4 bit 0,87 GB, M3) = 52.2%
```

Trần chỉ áp cho decode. Nếu số bạn đo vượt trần, gần như chắc bạn đang đọc dòng prefill (`pp 512`, `prompt eval rate`).

### Bài 4 (Dễ) — Chọn model theo giấy phép và kích thước

Với mỗi tình huống, chọn một model từ bảng mục 1 Bài giảng 1, hoặc nói điều kiện phải đáp ứng. Máy chạy là RTX 5060 8 GB nếu đề không nói khác. (a) Một công ty nhỏ bán chatbot cho khách hàng, muốn model cỡ khoảng 7B. (b) Cùng công ty, muốn bản khoảng 3B cho nhẹ, và định chọn Qwen2.5-3B-Instruct. (c) Bạn fine-tune Llama 3.2 3B rồi muốn phát hành dưới tên "VietChat". (d) Một ứng dụng có 1 tỷ người dùng hoạt động mỗi tháng muốn dùng Llama 3.2. (e) Một nhóm nghiên cứu cần tái lập toàn bộ quá trình train, kể cả dữ liệu. (f) Dùng DeepSeek-R1-Distill-Llama-8B trong sản phẩm, vì "DeepSeek là MIT". (g) Bạn chia sẻ adapter LoRA train trên Qwen2.5-1.5B-Instruct ở Lab 10. (h) Dùng Gemma 4 E2B cho sản phẩm.

Gợi ý. Đọc dòng License của đúng repo mình tải, không phải của cả họ. Model phái sinh mang theo giấy phép của model gốc. Kích thước lấy từ Bài 2–3.

Lời giải.

| Tình huống | Chọn hoặc điều kiện | Lý do (theo bài giảng) |
| --- | --- | --- |
| (a) Chatbot thương mại, \~7B | Qwen2.5-7B-Instruct, GGUF Q4\_K\_M | apache-2.0; Q4\_K\_M ước 4,34 GiB vừa 8 GB, Q8\_0 (7,53 GiB) thì không (Bài 3) |
| (b) Bản \~3B | Không dùng Qwen2.5-3B nếu chưa đọc điều khoản; chọn Qwen2.5-1.5B-Instruct hoặc Qwen3-4B | Qwen2.5-3B dùng qwen-research, khác 0,5B, 1,5B, 7B; README Qwen3 ghi mọi model open-weight là Apache 2.0 |
| (c) Phát hành bản fine-tune Llama 3.2 | Đặt "Llama" ở đầu tên (ví dụ "Llama-VietChat") và ghi "Built with Llama" | Llama 3.2 Community License |
| (d) 1 tỷ người dùng/tháng | Phải xin phép Meta riêng | Ngưỡng 700 triệu người dùng hoạt động mỗi tháng |
| (e) Tái lập cả dữ liệu | OLMo 2 (1B hoặc 7B Instruct) | Apache 2.0, công bố cả dữ liệu, code, log, checkpoint |
| (f) R1-Distill-Llama-8B | Tuân cả giấy phép Llama 3.1 | MIT cho code và trọng số của DeepSeek, nhưng model gốc là Llama 3.1; bản Distill-Qwen-1.5B thì gốc Qwen2.5 (Apache 2.0) |
| (g) Chia sẻ adapter | Ghi giấy phép apache-2.0 của Qwen2.5-1.5B-Instruct | Adapter vô dụng nếu không có trọng số gốc, nên giấy phép gốc đi theo nó |
| (h) Gemma 4 E2B | Tự đọc trang điều khoản trước khi dùng | Bài giảng chưa mở được trang điều khoản Gemma |

Hai lỗi hay gặp: đọc License của một model trong họ rồi áp cho cả họ (Qwen2.5-3B khác các cỡ còn lại), và coi "open weights" là "muốn làm gì cũng được". Với (c) và (d), repo Llama trên Hugging Face còn bị khoá: phải đăng nhập và chấp nhận điều khoản mới tải được.

### Bài 5 (Vừa) — Dựng chat template bằng tay, rồi tìm lỗi khi thiếu `<|im_end|>`

(a) Không dùng Jinja, viết hàm Python dựng chuỗi chat template của Qwen2.5 (phần không có tool) cho một danh sách `messages`, rồi kiểm nó ra đúng chuỗi mà Jinja2 in ở Bài giảng 1 mục 7 cho câu "Thủ đô của Nhật là gì?". (b) Dựng chuỗi train của một mẫu Lab 10 (system + user + assistant). Phần nào được tính loss khi che prompt? Có bao nhiêu `<|im_start|>` và `<|im_end|>`? (c) Một bạn tự ghép chuỗi train bằng f-string và quên `<|im_end|>` sau câu trả lời. Phần được tính loss thiếu gì, và sau fine-tune model sẽ có triệu chứng gì? (d) Nếu quên `<|im_end|>` sau lượt user thì sao?

Gợi ý. Mỗi lượt là `<|im_start|>` + vai + `\n` + nội dung + `<|im_end|>` + `\n`. Không có system thì template tự chèn câu "You are Qwen, …". `add_generation_prompt=True` thêm `<|im_start|>assistant\n`. Phần được tính loss là mọi thứ sau prompt đã có dòng assistant.

Lời giải.

(a) Hàm chỉ cần ba quy tắc ở gợi ý; code in `True`, tức trùng từng ký tự với Jinja2. Đó cũng là chuỗi mà `llama-server /apply-template` trả về ở Bài giảng 1.

(b) Chuỗi train = prompt (system, user, rồi `<|im_start|>assistant\n`) + 4 dòng đáp án + `<|im_end|>\n`. Phần tính loss là 4 dòng đáp án và token kết thúc `<|im_end|>`; đây đúng là đoạn mà `qlora_train.py --dry_run` ở Lab 10 phải in ra. Chuỗi đầy đủ có 3 `<|im_start|>` và 3 `<|im_end|>`. (Lúc sinh, chuỗi đưa vào model chỉ có 3 `<|im_start|>` và 2 `<|im_end|>`, như tự kiểm tra ở Lab 9 Bước 5: lượt assistant còn mở.)

(c) Phần tính loss không còn `<|im_end|>`. Model không bao giờ được dạy sinh token 151645 sau câu trả lời, nên sau fine-tune nó viết xong 4 dòng rồi viết tiếp: lặp dòng, bịa thêm một lượt user, chạy tới `max_tokens`. Trong API, dấu hiệu là `finish_reason: "length"` thay vì `"stop"`. Đây là dòng "Sau fine-tune output lặp dòng hoặc không dừng" trong bảng Nếu bị kẹt của Lab 10. Cách tránh: đừng tự ghép chuỗi, dùng `apply_chat_template` hoặc để TRL, mlx-lm áp template.

(d) Chuỗi chỉ còn 1 `<|im_end|>` cho 3 `<|im_start|>`: ranh giới giữa câu user và lượt assistant biến mất. Model thấy một dãy token khác hẳn lúc post-train, nên vẫn chạy, không báo lỗi, nhưng trả lời kém hoặc lẫn vai.

```python
# b5_template.py — dựng chuỗi chat template Qwen2.5 bằng tay (không Jinja), rồi tìm lỗi khi thiếu <|im_end|>
SYS_MAC_DINH = "You are Qwen, created by Alibaba Cloud. You are a helpful assistant."

def qwen_chat(messages, add_generation_prompt=True):
    if messages[0]["role"] != "system":                       # không có system -> chèn system mặc định
        messages = [{"role": "system", "content": SYS_MAC_DINH}] + messages
    s = "".join(f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n" for m in messages)
    return s + ("<|im_start|>assistant\n" if add_generation_prompt else "")

# (a) đối chiếu với kết quả Jinja2 thật ở Bài giảng 1, mục 7
bai_giang = ("<|im_start|>system\nYou are Qwen, created by Alibaba Cloud. You are a helpful assistant.<|im_end|>\n"
             "<|im_start|>user\nThủ đô của Nhật là gì?<|im_end|>\n<|im_start|>assistant\n")
s = qwen_chat([{"role": "user", "content": "Thủ đô của Nhật là gì?"}])
print("(a) trung voi ban Jinja2 cua bai giang:", s == bai_giang)

# (b) một mẫu train của Lab 10: system + user + assistant; phần được tính loss = sau "<|im_start|>assistant\n"
SYSTEM = "Bạn trích lịch hẹn ... (rút gọn)"
cau = "Ghi giúp: hôm 12/4/2026 lúc 8 giờ rưỡi tối họp với anh Hải tại quán cà phê Cộng."
dap = "NGÀY: 12/04/2026\nGIỜ: 20:30\nĐỊA ĐIỂM: quán cà phê Cộng\nNGƯỜI: anh Hải"
msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": cau}, {"role": "assistant", "content": dap}]
dung = qwen_chat(msgs, add_generation_prompt=False)
prompt = qwen_chat(msgs[:2], add_generation_prompt=True)
print("(b) chuoi train bat dau bang prompt:", dung.startswith(prompt))
print("(b) phan tinh loss:", repr(dung[len(prompt):]))
print("(b) dem: <|im_start|> =", dung.count("<|im_start|>"), "| <|im_end|> =", dung.count("<|im_end|>"))

# (c) lỗi: tự ghép chuỗi train và quên <|im_end|> sau câu trả lời
sai = prompt + dap + "\n"
print("(c) phan tinh loss khi thieu:", repr(sai[len(prompt):]), "| co <|im_end|>:", "<|im_end|>" in sai[len(prompt):])

# (d) lỗi: quên <|im_end|> sau lượt user -> ranh giới lượt biến mất
sai2 = (f"<|im_start|>system\n{SYSTEM}<|im_end|>\n<|im_start|>user\n{cau}\n"
        "<|im_start|>assistant\n")
print("(d) so <|im_start|> =", sai2.count("<|im_start|>"), "| so <|im_end|> =", sai2.count("<|im_end|>"))
```

Kết quả (đã chạy):

```bash
(a) trung voi ban Jinja2 cua bai giang: True
(b) chuoi train bat dau bang prompt: True
(b) phan tinh loss: 'NGÀY: 12/04/2026\nGIỜ: 20:30\nĐỊA ĐIỂM: quán cà phê Cộng\nNGƯỜI: anh Hải<|im_end|>\n'
(b) dem: <|im_start|> = 3 | <|im_end|> = 3
(c) phan tinh loss khi thieu: 'NGÀY: 12/04/2026\nGIỜ: 20:30\nĐỊA ĐIỂM: quán cà phê Cộng\nNGƯỜI: anh Hải\n' | co <|im_end|>: False
(d) so <|im_start|> = 3 | so <|im_end|> = 1
```

Code này chỉ để hiểu cấu trúc. Template thật của Qwen2.5 còn nhánh `tools`; khi chạy hay train, luôn để `tokenizer.apply_chat_template` hoặc công cụ áp template nằm trong file model.

### Bài 6 (Vừa) — Loss khi che và khi không che prompt

Một mẫu có 10 vị trí cần đoán: 6 vị trí thuộc prompt (system và câu user), 4 vị trí thuộc trả lời (3 token đáp án và `<|im_end|>`). Giả sử sau vài chục bước train, model gán cho token đúng các xác suất 0,9; 0,8; 0,95; 0,9; 0,3; 0,2 ở prompt và 0,1; 0,05; 0,2; 0,5 ở trả lời (số giả định). (a) Tính loss khi không che, khi che prompt, và loss riêng của prompt. (b) Viết mảng `labels` kiểu Hugging Face cho `input_ids` = 100…109. (c) Với prompt 6, 120, 200 token và trả lời 4, 30, 20 token, phần trả lời chiếm bao nhiêu % số vị trí của loss khi không che? (d) Lab 10 Bước 4 bảo chạy lại một lần không có `--mask-prompt`. Giải thích vì sao log loss lúc đó trông "tốt hơn", và vì sao đó là ảo giác.

Gợi ý. Loss = tổng −ln p trên các vị trí được tính, chia cho số vị trí được tính (Bài giảng 2, mục 3). Vị trí bị che có nhãn −100.

Lời giải.

(a) −ln p ở prompt: 0,105; 0,223; 0,051; 0,105; 1,204; 1,609, tổng 3,299. Ở trả lời: 2,303; 2,996; 1,609; 0,693, tổng 7,601. Không che: (3,299 + 7,601) / 10 = 1,090. Che prompt: 7,601 / 4 = 1,900. Riêng prompt: 3,299 / 6 = 0,550.

(b) `labels` = \[−100, −100, −100, −100, −100, −100, 106, 107, 108, 109\]. `input_ids` giữ nguyên: model vẫn đọc prompt làm ngữ cảnh, chỉ không bị chấm ở đó.

(c) 40,0%, 20,0% và 9,1%.

(d) System prompt của Lab 10 giống hệt nhau ở cả 300 mẫu, nên model đoán nó rất nhanh. Khi không che, loss là trung bình trên cả những token dễ đó, nên con số thấp hơn (1,090 so với 1,900 ở câu a) dù phần trả lời không tốt hơn chút nào. So sánh hai log chỉ có nghĩa khi cùng cách che. Tệ hơn, một phần gradient đi vào việc học thuộc system prompt và câu user, thứ model không bao giờ phải viết.

```python
# b6_mask.py — loss khi che và khi không che prompt; xác suất token đúng là số giả định
import numpy as np
IGNORE = -100

def ce(p_true, labels_mask):
    """p_true: xác suất model gán cho token đúng ở mỗi vị trí; labels_mask: True = được tính loss"""
    nll = -np.log(p_true)
    return nll[labels_mask].sum() / labels_mask.sum()

# (a) 10 vị trí: 6 vị trí prompt (system + câu user), 4 vị trí trả lời (3 token đáp án + <|im_end|>)
p = np.array([0.9, 0.8, 0.95, 0.9, 0.3, 0.2,   0.1, 0.05, 0.2, 0.5])
is_resp = np.array([False] * 6 + [True] * 4)
full = ce(p, np.ones(10, bool)); masked = ce(p, is_resp)
print(f"(a) khong che: {full:.3f} | che prompt: {masked:.3f} | rieng prompt: {ce(p, ~is_resp):.3f}")
nll = -np.log(p)
print(f"    tong -ln p phan tra loi = {nll[is_resp].sum():.3f}, phan prompt = {nll[~is_resp].sum():.3f}")

# (b) nhãn kiểu Hugging Face: input_ids giữ nguyên, labels = -100 ở vị trí prompt
input_ids = np.arange(100, 110)
labels = np.where(is_resp, input_ids, IGNORE)
print("(b) labels:", labels.tolist(), "| so token tinh loss:", int((labels != IGNORE).sum()))

# (c) phần trả lời chiếm bao nhiêu % tổng số token được chấm khi KHÔNG che
for P, R in [(6, 4), (120, 30), (200, 20)]:
    print(f"(c) prompt {P:3d}, tra loi {R:2d}: tra loi chiem {R / (P + R):5.1%} so vi tri trong loss khong che")
```

Kết quả (đã chạy):

```bash
(a) khong che: 1.090 | che prompt: 1.900 | rieng prompt: 0.550
    tong -ln p phan tra loi = 7.601, phan prompt = 3.299
(b) labels: [-100, -100, -100, -100, -100, -100, 106, 107, 108, 109] | so token tinh loss: 4
(c) prompt   6, tra loi  4: tra loi chiem 40.0% so vi tri trong loss khong che
(c) prompt 120, tra loi 30: tra loi chiem 20.0% so vi tri trong loss khong che
(c) prompt 200, tra loi 20: tra loi chiem  9.1% so vi tri trong loss khong che
```

Ba xác suất ở phần trả lời trùng ví dụ của Bài giảng 2 (chỉ khác thứ tự), nên loss khi che cũng ra 1,900 như ở đó.

### Bài 7 (Vừa) — Đếm tham số LoRA theo r và target modules

Dùng config Qwen2.5-1.5B như `count_lora.py` của Lab 10. (a) Tính tay số tham số LoRA của `q_proj`, `k_proj` và `gate_proj` trong một lớp với r = 16. (b) Đếm tổng cho năm cấu hình: r = 8 chỉ q, v trên 28 lớp; r = 16 all-linear trên 28 lớp (PC ở Lab 10); r = 8 all-linear trên 16 lớp (giả định cho Mac, vì `--num-layers` mặc định 16); r = 16 q, k, v, o; r = 64 all-linear. Mỗi cấu hình bằng bao nhiêu % N, nặng bao nhiêu MiB ở bf16 và cần bao nhiêu MiB khi train (fp32 + gradient + 2 mômen Adam, 16 byte)? (c) Ba ma trận MLP chiếm bao nhiêu % tham số LoRA của một lớp? (d) Vì sao `print_trainable_parameters()` của PEFT có thể in phần trăm khác 1,20% dù số tham số đúng 18.464.768?

Gợi ý. Mỗi Linear d\_in → d\_out thêm r(d\_in + d\_out). `k_proj`, `v_proj` ra 2 × 128 = 256 chiều vì GQA. MiB = 2²⁰ byte.

Lời giải.

(a) `q_proj`: 16 × (1536 + 1536) = 49.152. `k_proj`: 16 × (1536 + 256) = 28.672. `gate_proj`: 16 × (1536 + 8960) = 167.936.

(b) q, v r = 8: 1.089.536 (0,07%), 2,1 MiB bf16, 16,6 MiB khi train. All-linear r = 16, 28 lớp: 18.464.768 (1,20%), 35,2 MiB, 281,8 MiB. All-linear r = 8, 16 lớp: 5.275.648 (0,34%), 10,1 MiB, 80,5 MiB. q, k, v, o r = 16: 4.358.144 (0,28%), 8,3 MiB, 66,5 MiB. All-linear r = 64: 73.859.072 (4,78%), 140,9 MiB, 1127,0 MiB.

(c) Một lớp r = 16: MLP 3 × 167.936 = 503.808 trên tổng 659.456, tức 76,4%. Vì vậy cùng r, all-linear tốn 8,47 lần so với chỉ q, v.

(d) Mẫu số của PEFT là tổng tham số đã gồm cả adapter, nên dù đếm đúng cũng ra 18.464.768 / 1.562.179.072 = 1,18%. Ngoài ra, như Lab 10 Bước 5 nói, khi model gốc nạp ở 4 bit, mẫu số mà PEFT dùng để đếm tổng tham số đã bị lượng tử hoá theo cách của nó, nên tỉ lệ in ra lệch. Số `trainable params` thì không phụ thuộc lượng tử hoá, vì A và B vẫn ở 16 bit.

```python
# b7_lora_count.py — số tham số LoRA của Qwen2.5-1.5B theo r, target modules và số lớp
d, ff, L, H, G = 1536, 8960, 28, 12, 2          # config Qwen2.5-1.5B như count_lora.py của Lab 10
N = 1_543_714_304
kv = G * (d // H)                                 # 2 × 128 = 256
shape = {"q_proj": (d, d), "k_proj": (d, kv), "v_proj": (d, kv), "o_proj": (d, d),
         "gate_proj": (d, ff), "up_proj": (d, ff), "down_proj": (ff, d)}
ALL = list(shape)

def lora(r, mods, n_lop=L):
    return n_lop * sum(r * sum(shape[m]) for m in mods)

cases = [("(a) r=8,  q,v, 28 lop", 8, ["q_proj", "v_proj"], L),
         ("(b) r=16, all-linear, 28 lop (PC Lab 10)", 16, ALL, L),
         ("(c) r=8,  all-linear, 16 lop (gia dinh Mac)", 8, ALL, 16),
         ("(d) r=16, q,k,v,o, 28 lop", 16, ["q_proj", "k_proj", "v_proj", "o_proj"], L),
         ("(e) r=64, all-linear, 28 lop (kieu QLoRA)", 64, ALL, L)]
for ten, r, mods, n in cases:
    p = lora(r, mods, n)
    print(f"{ten:44s} {p:>11,} = {100 * p / N:5.2f}% | bf16 {2 * p / 2**20:6.1f} MiB | fp32+Adam {16 * p / 2**20:7.1f} MiB")
mlp = sum(16 * sum(shape[m]) for m in ["gate_proj", "up_proj", "down_proj"])
lop = sum(16 * sum(shape[m]) for m in ALL)
print(f"(f) mot lop r=16: MLP {mlp:,} / {lop:,} = {mlp / lop:.1%}")
print(f"(g) q,v so voi all-linear (cung r): {lora(8, ALL) / lora(8, ['q_proj', 'v_proj']):.2f} lan")
```

Kết quả (đã chạy):

```bash
(a) r=8,  q,v, 28 lop                          1,089,536 =  0.07% | bf16    2.1 MiB | fp32+Adam    16.6 MiB
(b) r=16, all-linear, 28 lop (PC Lab 10)      18,464,768 =  1.20% | bf16   35.2 MiB | fp32+Adam   281.8 MiB
(c) r=8,  all-linear, 16 lop (gia dinh Mac)    5,275,648 =  0.34% | bf16   10.1 MiB | fp32+Adam    80.5 MiB
(d) r=16, q,k,v,o, 28 lop                      4,358,144 =  0.28% | bf16    8.3 MiB | fp32+Adam    66.5 MiB
(e) r=64, all-linear, 28 lop (kieu QLoRA)     73,859,072 =  4.78% | bf16  140.9 MiB | fp32+Adam  1127.0 MiB
(f) mot lop r=16: MLP 503,808 / 659,456 = 76.4%
(g) q,v so voi all-linear (cung r): 8.47 lan
```

Cấu hình Mac ở dòng (c) chỉ là giả định: Lab 10 chưa kiểm được `mlx_lm.lora` gắn adapter vào module nào. So với số tham số mà lệnh in lúc bắt đầu train, rồi ghi vào README dòng nào khớp.

### Bài 8 (Vừa) — Bộ nhớ khi full fine-tune, LoRA và QLoRA

Chỉ tính phần cố định (trọng số, gradient, trạng thái AdamW), chưa tính activation. (a) Với Qwen2.5-1.5B và adapter all-linear r = 16 (18.464.768 tham số), tính bộ nhớ cho full fine-tune (16N), LoRA trên model gốc bf16 (2N + 16 N\_LoRA) và QLoRA trên model gốc NF4 có double quantization (4,127 / 8 × N + 16 N\_LoRA). (b) Làm lại cho một model 7B với N = 7,0 tỷ và adapter bằng 0,6% N (hai giả định của Bài giảng 2 mục 7). (c) So từng con số với ngưỡng 7,0 GiB của card 8 GB: còn lại bao nhiêu cho activation? (d) Vì sao số QLoRA ở đây là chặn dưới, và `qlora_train.py` ở Lab 10 dự kiến model 4 bit chiếm bao nhiêu?

Gợi ý. AdamW tốn 16 byte mỗi tham số được train: trọng số fp32 4, gradient 4, m và v 8 (Tuần 11). Tham số đóng băng không cần gradient hay m, v. 4,127 = 4 + 8/64 + 32/(64 × 256).

Lời giải.

(a) Full: 16 × 1,544 × 10⁹ byte = 23,00 GiB. LoRA: 3,15 GiB (2,88 cho model gốc bf16, 0,28 cho adapter). QLoRA: 1,02 GiB (0,74 cho model gốc NF4, 0,28 cho adapter).

(b) Full: 104,31 GiB. LoRA: 13,66 GiB (13,04 gốc bf16, 0,63 adapter). QLoRA: 3,99 GiB (3,36 gốc NF4, 0,63 adapter).

(c) 1,5B: full thiếu 16,00 GiB; LoRA còn 3,85 GiB; QLoRA còn 5,98 GiB. 7B: full thiếu 97,31 GiB; LoRA thiếu 6,66 GiB; QLoRA còn 3,01 GiB. Kết luận đúng như Bài giảng 2: model 1,5B chạy LoRA bf16 được, QLoRA thì rộng; model 7B chỉ còn QLoRA, kèm gradient checkpointing và batch nhỏ.

(d) Công thức bỏ qua activation, buffer của CUDA, và các tensor không lượng tử hoá. Bài QLoRA đo được 5.048 MB cho riêng model gốc 4 bit của LLaMA 7B, cao hơn khá nhiều so với 3,36 GiB. Ở Lab 10, `qlora_train.py` dự kiến model 4 bit chiếm cỡ 1–1,5 GiB (embedding giữ bf16), tức hơn 0,74 GiB của công thức; hãy ghi số `get_memory_footprint()` và VRAM đỉnh của bạn vào README.

```python
# b8_mem.py — phần bộ nhớ cố định khi full fine-tune, LoRA (gốc bf16), QLoRA (gốc NF4 + DQ); chưa tính activation
GiB = 2**30
DQ = 4 + 8 / 64 + 32 / (64 * 256)                      # 4,127 bit/tham số (Bài giảng 2, mục 7)
NGUONG = 7.0                                           # GiB dùng được của card 8 GB (tuần 11)
for ten, N, n_lora in [("Qwen2.5-1.5B, r=16 all-linear", 1_543_714_304, 18_464_768),
                       ("model 7B (so tron), adapter 0,6%", 7.0e9, 0.006 * 7.0e9)]:
    full = 16 * N
    lora = 2 * N + 16 * n_lora
    qlora = N * DQ / 8 + 16 * n_lora
    print(f"{ten}:")
    for k, v in [("full fine-tune 16N", full), ("LoRA: 2N + 16 N_lora", lora), ("QLoRA: 4,127/8 N + 16 N_lora", qlora)]:
        con = NGUONG - v / GiB
        print(f"   {k:30s} {v / GiB:6.2f} GiB | con lai cho activation tren 8 GB: {con:6.2f} GiB")
```

Kết quả (đã chạy):

```bash
Qwen2.5-1.5B, r=16 all-linear:
   full fine-tune 16N              23.00 GiB | con lai cho activation tren 8 GB: -16.00 GiB
   LoRA: 2N + 16 N_lora             3.15 GiB | con lai cho activation tren 8 GB:   3.85 GiB
   QLoRA: 4,127/8 N + 16 N_lora     1.02 GiB | con lai cho activation tren 8 GB:   5.98 GiB
model 7B (so tron), adapter 0,6%:
   full fine-tune 16N             104.31 GiB | con lai cho activation tren 8 GB: -97.31 GiB
   LoRA: 2N + 16 N_lora            13.66 GiB | con lai cho activation tren 8 GB:  -6.66 GiB
   QLoRA: 4,127/8 N + 16 N_lora     3.99 GiB | con lai cho activation tren 8 GB:   3.01 GiB
```

Phần adapter khi train (0,28 GiB với r = 16) nhỏ hơn model gốc bf16 khoảng 10 lần, nên chọn r ít ảnh hưởng tới việc vừa máy; thứ quyết định là model gốc ở 2 byte hay 4,127 bit.

### Bài 9 (Vừa) — Hệ số α/r và rsLoRA

(a) Tính α/r và α/√r cho năm cấu hình: PEFT mặc định (r = 8, α = 8), Lab 10 PC (r = 16, α = 32), QLoRA phụ lục B.2 (r = 64, α = 16), và hai cấu hình giữ α = 16 với r = 16 và r = 64. (b) Một bạn thấy Lab 10 dùng r = 16, α = 32 nên đổi sang r = 64 mà giữ α = 32 và lr = 2e-4, với lý do "r lớn học được nhiều hơn". Đường LoRA bị nhân với hệ số nào trước và sau khi đổi? (c) Thí nghiệm số: cho A, B có phần tử cùng độ lớn ở mọi r (giả định để minh hoạ, không phải trạng thái lúc khởi tạo), đo |BAx| với r = 4, 16, 64, 256, rồi nhân với α/r và α/√r. Hệ số nào giữ độ lớn của ΔWx gần như không đổi khi r tăng? (d) Khi nào nên dùng `use_rslora=True`?

Gợi ý. h = W₀x + (α/r)BAx (Bài giảng 2, mục 5). PEFT với `use_rslora=True` đổi hệ số thành α/√r. BAx là tổng của r số hạng; tổng r số ngẫu nhiên độc lập lớn lên cỡ √r.

Lời giải.

(a) PEFT mặc định: α/r = 1, α/√r = 2,83. Lab 10 PC: 2 và 8. QLoRA: 0,25 và 2. Giữ α = 16: r = 16 cho 1 và 4; r = 64 cho 0,25 và 2.

(b) Trước: 32 / 16 = 2. Sau: 32 / 64 = 0,5. Đường LoRA bị nhân nhỏ đi 4 lần, nên với cùng lr, model học chậm đi. Bạn đó đổi hai thứ cùng lúc (sức chứa và tốc độ học), nên kết quả không trả lời được câu "r lớn có tốt hơn không". Bài LoRA và bài QLoRA đều thấy r không ảnh hưởng rõ; muốn thử r thì đổi α theo (giữ α = 2r như Lab 10) và chỉ đổi một thứ mỗi lần.

(c) Xem các dòng "(b)" trong kết quả code. |BAx| tăng gần gấp đôi mỗi khi r tăng 4 lần (0,76 → 1,48 → 3,14 → 6,14), đúng quy luật √r. Nhân với α/r thì kết quả co lại theo 1/√r (3,04 → 0,38); nhân với α/√r thì giữ quanh 6 ở mọi r.

(d) Khi muốn so nhiều r với cùng α và cùng lr, hoặc dùng r lớn (64 trở lên): theo thí nghiệm (c), α/√r giữ độ lớn của ΔWx gần như không đổi khi r đổi. Với r = 8–16 và α = r hay 2r như các lab, hệ số thường α/r đủ dùng. Đổi qua lại giữa hai cách thì phải chỉnh lại lr.

```python
# b9_scale.py — hệ số α/r (LoRA) và α/√r (rsLoRA, PEFT use_rslora=True); thí nghiệm số về độ lớn của ΔW x
import numpy as np
cfgs = [("PEFT mac dinh", 8, 8), ("Lab 10 PC", 16, 32), ("QLoRA phu luc B.2", 64, 16),
        ("giu alpha=16, r=16", 16, 16), ("giu alpha=16, r=64", 64, 16)]
for ten, r, a in cfgs:
    print(f"(a) {ten:20s} r={r:2d}, alpha={a:2d}: alpha/r = {a / r:5.3f} | alpha/sqrt(r) = {a / np.sqrt(r):5.3f}")

# (b) A, B có phần tử cùng độ lớn (giả định để minh hoạ), x ngẫu nhiên: |B A x| lớn lên theo √r
rng = np.random.default_rng(0)
d, alpha = 1536, 16
x = rng.normal(0, 1, d)
for r in (4, 16, 64, 256):
    vals = []
    for _ in range(20):
        A = rng.normal(0, 1 / np.sqrt(d), (r, d)); B = rng.normal(0, 0.01, (d, r))
        vals.append(np.linalg.norm(B @ (A @ x)))
    m = np.mean(vals)
    print(f"(b) r={r:3d}: |BAx| ~ {m:.4f} | x alpha/r -> {m * alpha / r:.4f} | x alpha/sqrt(r) -> {m * alpha / np.sqrt(r):.4f}")
```

Kết quả (đã chạy):

```bash
(a) PEFT mac dinh        r= 8, alpha= 8: alpha/r = 1.000 | alpha/sqrt(r) = 2.828
(a) Lab 10 PC            r=16, alpha=32: alpha/r = 2.000 | alpha/sqrt(r) = 8.000
(a) QLoRA phu luc B.2    r=64, alpha=16: alpha/r = 0.250 | alpha/sqrt(r) = 2.000
(a) giu alpha=16, r=16   r=16, alpha=16: alpha/r = 1.000 | alpha/sqrt(r) = 4.000
(a) giu alpha=16, r=64   r=64, alpha=16: alpha/r = 0.250 | alpha/sqrt(r) = 2.000
(b) r=  4: |BAx| ~ 0.7600 | x alpha/r -> 3.0401 | x alpha/sqrt(r) -> 6.0802
(b) r= 16: |BAx| ~ 1.4817 | x alpha/r -> 1.4817 | x alpha/sqrt(r) -> 5.9269
(b) r= 64: |BAx| ~ 3.1429 | x alpha/r -> 0.7857 | x alpha/sqrt(r) -> 6.2858
(b) r=256: |BAx| ~ 6.1361 | x alpha/r -> 0.3835 | x alpha/sqrt(r) -> 6.1361
```

Lab 10 ghi một file `adapter_config.json` do mlx-lm tạo có `"rank": 8, "scale": 20.0`. Bài chưa mở mã nguồn mlx-lm để biết `scale` được dùng thế nào, nên đừng tự quy đổi nó sang α của PEFT; so tốc độ học giữa hai công cụ bằng log loss, không bằng con số này.

### Bài 10 (Vừa) — Merge adapter LoRA bằng numpy

Cho W₀ = \[\[1, 0, 2\], \[0, 1, −1\]\] (2 × 3), adapter r = 2 đã train với A = \[\[1, 0, 1\], \[0, 2, 0\]\], B = \[\[0,5; 0\], \[0; −0,25\]\], α = 4, và x = (1, 1, 1). (a) Tính Ax, BAx và (α/r)BAx. (b) Tính ΔW = (α/r)BA và W = W₀ + ΔW. (c) Kiểm h = W₀x + (α/r)BAx bằng Wx. (d) Nếu quên hệ số α/r khi merge (W₀ + BA), output sai thế nào? (e) Gỡ adapter khỏi W đã merge. (f) Với ma trận cỡ `q_proj` của Qwen2.5-1.5B và r = 16, merge xong số tham số là bao nhiêu, và vì sao merge không làm chậm lúc chạy?

Gợi ý. Nhân phải sang trái: Ax trước (r số), rồi B. α/r = 4 / 2 = 2.

Lời giải.

(a) Ax = (1 + 0 + 1, 0 + 2 + 0) = (2, 2). BAx = (0,5 × 2, −0,25 × 2) = (1, −0,5). Nhân 2: (2, −1).

(b) BA = \[\[0,5; 0; 0,5\], \[0; −0,5; 0\]\], nhân 2 được ΔW = \[\[1, 0, 1\], \[0, −1, 0\]\]. W = \[\[2, 0, 3\], \[0, 0, −1\]\].

(c) W₀x = (1 + 0 + 2, 0 + 1 − 1) = (3, 0); cộng (2, −1) được (5, −1). Wx = (2 + 0 + 3, 0 + 0 − 1) = (5, −1). Bằng nhau.

(d) (W₀ + BA)x = (3, 0) + (1, −0,5) = (4, −0,5): phần adapter chỉ còn một nửa. Đây là lỗi khi tự viết code merge; công cụ (`mlx_lm.fuse`, `merge_and_unload` của PEFT) đã nhân hệ số sẵn.

(e) W − ΔW = W₀, trùng từng số. Muốn đổi việc, trừ ΔW rồi cộng adapter khác.

(f) Trước khi merge: 1536 × 1536 + 16 × 1536 × 2 = 2.408.448 số; sau khi merge còn đúng 2.359.296 số của W, sai khác output cỡ 10⁻¹⁵. Lúc chạy chỉ còn một phép nhân ma trận như model gốc, nên không thêm độ trễ; đó cũng là lý do phải merge trước khi chuyển sang GGUF cho Ollama hay llama.cpp.

```python
# b10_merge.py — merge adapter LoRA vào W bằng numpy: W = W0 + (alpha/r) B A; gỡ ra; đổi adapter
import numpy as np
W0 = np.array([[1.0, 0.0, 2.0],
               [0.0, 1.0, -1.0]])                 # d_out=2, d_in=3, đóng băng
A = np.array([[1.0, 0.0, 1.0],
              [0.0, 2.0, 0.0]])                   # r=2 × d_in=3
B = np.array([[0.5, 0.0],
              [0.0, -0.25]])                      # d_out=2 × r=2 (đã train)
alpha, r = 4, 2
s = alpha / r
x = np.array([1.0, 1.0, 1.0])

h_lora = W0 @ x + s * B @ (A @ x)                 # hai đường song song, như lúc train
dW = s * B @ A
W = W0 + dW                                        # merge
print("(a) A x =", A @ x, "| B A x =", B @ (A @ x), "| (alpha/r) B A x =", s * B @ (A @ x))
print("(b) dW = (alpha/r) B A =\n", dW)
print("(b) W merge =\n", W)
print("(c) h hai duong =", h_lora, "| W x =", W @ x, "| bang nhau:", np.allclose(h_lora, W @ x))
print("(d) quen he so alpha/r khi merge: (W0 + BA) x =", (W0 + B @ A) @ x)
print("(e) go adapter: W - dW == W0:", np.allclose(W - dW, W0))
# (f) ma trận thật cỡ q_proj Qwen2.5-1.5B, r=16: merge xong số tham số không đổi
rng = np.random.default_rng(0)
d = 1536; r16 = 16
W0b = rng.normal(0, 0.02, (d, d)); Ab = rng.normal(0, 0.02, (r16, d)); Bb = rng.normal(0, 0.02, (d, r16))
xb = rng.normal(0, 1, d)
Wm = W0b + 2.0 * Bb @ Ab
print(f"(f) 1536x1536, r=16: sai khac {np.abs(W0b @ xb + 2.0 * Bb @ (Ab @ xb) - Wm @ xb).max():.1e} | "
      f"tham so truoc merge {W0b.size + Ab.size + Bb.size:,}, sau merge {Wm.size:,}")
```

Kết quả (đã chạy):

```bash
(a) A x = [2. 2.] | B A x = [ 1.  -0.5] | (alpha/r) B A x = [ 2. -1.]
(b) dW = (alpha/r) B A =
 [[ 1.  0.  1.]
 [ 0. -1.  0.]]
(b) W merge =
 [[ 2.  0.  3.]
 [ 0.  0. -1.]]
(c) h hai duong = [ 5. -1.] | W x = [ 5. -1.] | bang nhau: True
(d) quen he so alpha/r khi merge: (W0 + BA) x = [ 4.  -0.5]
(e) go adapter: W - dW == W0: True
(f) 1536x1536, r=16: sai khac 2.7e-15 | tham so truoc merge 2,408,448, sau merge 2,359,296
```

Lab 10 nạp adapter QLoRA lên model gốc NF4 khi sinh (`predict_hf.py`), vì adapter học trên model đã lượng tử hoá. Merge vào bản bf16 (`--no4bit`) là một phép cộng lên một W₀ hơi khác, nên output có thể lệch nhẹ; đo lại 50 câu nếu bạn đổi cách nạp.

### Bài 11 (Khó) — Lượng tử hoá NF4 một khối

Để tính tay, giả sử một khối chỉ có 8 trọng số (QLoRA dùng khối 64): w = (0,012; −0,05; 0,003; 0,021; −0,008; 0,035; −0,017; 0). Dùng 16 mức NF4 của Appendix E bài QLoRA (Bài giảng 2, mục 7). (a) Tính hằng số absmax c và w/c. (b) Với mỗi số, tìm mức NF4 gần nhất, mã 4 bit (chỉ số 0–15), giá trị giải lượng tử và sai số. (c) Làm lại bằng int4 đều 15 mức (−7…7)/7 như Tuần 12. So sai số tương đối của cả khối. (d) Khối 8 số chiếm bao nhiêu byte? Với khối 64 thật, mỗi tham số tốn bao nhiêu bit khi có và không có double quantization? (e) Trong QLoRA, các mã 4 bit này có được cập nhật khi train không?

Gợi ý. c = max |w|. 16 mức NF4 (làm tròn 4 chữ số): −1; −0,6962; −0,5251; −0,3949; −0,2844; −0,1848; −0,0911; 0; 0,0796; 0,1609; 0,2461; 0,3379; 0,4407; 0,5626; 0,7230; 1. Giải lượng tử = mức × c.

Lời giải.

(a) c = 0,05. w/c = (0,24; −1; 0,06; 0,42; −0,16; 0,7; −0,34; 0).

(b) 0,24 → 0,2461 (mã 10) → 0,01231, sai +0,00031 (đúng ví dụ của Bài giảng 2). −1 → −1 (mã 0) → −0,05, sai 0. 0,06 → 0,0796 (mã 8) → 0,00398, sai +0,00098. 0,42 → 0,4407 (mã 12) → 0,02204, sai +0,00104. −0,16 → −0,1848 (mã 5) → −0,00924, sai −0,00124. 0,7 → 0,7230 (mã 14) → 0,03615, sai +0,00115. −0,34 nằm giữa −0,2844 (cách 0,0556) và −0,3949 (cách 0,0549), nên chọn −0,3949 (mã 3) → −0,01975, sai −0,00275. 0 → 0 (mã 7), sai 0.

(c) Int4 đều làm tròn u × 7: 0,012 → 2/7 × 0,05 = 0,01429; 0,003 → 0; −0,017 → −2/7 × 0,05 = −0,01429. Sai số tương đối cả khối: NF4 5,18%, int4 đều 7,02%; sai lớn nhất 0,00275 và 0,00300. NF4 có nhiều mức gần 0 hơn, đúng chỗ trọng số dày nhất.

(d) 8 mã × 4 bit = 4 byte, cộng 4 byte hằng số fp32: hằng số chiếm một nửa khối, vì vậy khối thật phải lớn. Khối 64: 4 + 32/64 = 4,5 bit; có double quantization: 4 + 8/64 + 32/(64 × 256) = 4,127 bit.

(e) Không. Trọng số 4 bit đóng băng, chỉ được giải lượng tử về bf16 để tính; gradient đi qua W₀ để tới A, B, và chỉ A, B được cập nhật.

```python
# b11_nf4.py — lượng tử hoá NF4 một khối (absmax), so với int4 đều; khối 8 số để tính tay (QLoRA dùng khối 64)
import numpy as np
NF4 = np.array([-1.0, -0.6961928009986877, -0.5250730514526367, -0.39491748809814453,
    -0.28444138169288635, -0.18477343022823334, -0.09105003625154495, 0.0, 0.07958029955625534,
    0.16093020141124725, 0.24611230194568634, 0.33791524171829224, 0.44070982933044434,
    0.5626170039176941, 0.7229568362236023, 1.0])            # Appendix E bài QLoRA
INT4 = np.arange(-7, 8) / 7                                   # 15 mức đều, absmax int4 tuần 12

w = np.array([0.012, -0.05, 0.003, 0.021, -0.008, 0.035, -0.017, 0.0])
c = np.abs(w).max()                                           # hằng số absmax của khối
u = w / c
idx = np.abs(u[:, None] - NF4).argmin(1)                      # mã 4 bit = chỉ số mức gần nhất (0..15)
wq = NF4[idx] * c
print(f"absmax c = {c}")
for wi, ui, k, q in zip(w, u, idx, wq):
    print(f"  w={wi:+.3f}  w/c={ui:+.3f}  ma {k:2d} (muc {NF4[k]:+.4f})  -> {q:+.5f}  sai {q - wi:+.5f}")
i4 = np.round(u * 7) / 7 * c
for ten, z in [("NF4", wq), ("int4 deu", i4)]:
    print(f"{ten:8s}: sai so tuong doi khoi = {np.linalg.norm(z - w) / np.linalg.norm(w):.2%}, "
          f"sai lon nhat {np.abs(z - w).max():.5f}")
print("byte luu khoi 8 so: 8 x 4 bit =", 8 * 4 // 8, "byte ma + 4 byte hang so fp32")
print(f"khoi 64 that: {4 + 32 / 64:.3f} bit/tham so, co double quant {4 + 8 / 64 + 32 / (64 * 256):.3f}")
```

Kết quả (đã chạy):

```bash
absmax c = 0.05
  w=+0.012  w/c=+0.240  ma 10 (muc +0.2461)  -> +0.01231  sai +0.00031
  w=-0.050  w/c=-1.000  ma  0 (muc -1.0000)  -> -0.05000  sai +0.00000
  w=+0.003  w/c=+0.060  ma  8 (muc +0.0796)  -> +0.00398  sai +0.00098
  w=+0.021  w/c=+0.420  ma 12 (muc +0.4407)  -> +0.02204  sai +0.00104
  w=-0.008  w/c=-0.160  ma  5 (muc -0.1848)  -> -0.00924  sai -0.00124
  w=+0.035  w/c=+0.700  ma 14 (muc +0.7230)  -> +0.03615  sai +0.00115
  w=-0.017  w/c=-0.340  ma  3 (muc -0.3949)  -> -0.01975  sai -0.00275
  w=+0.000  w/c=+0.000  ma  7 (muc +0.0000)  -> +0.00000  sai +0.00000
NF4     : sai so tuong doi khoi = 5.18%, sai lon nhat 0.00275
int4 deu: sai so tuong doi khoi = 7.02%, sai lon nhat 0.00300
byte luu khoi 8 so: 8 x 4 bit = 4 byte ma + 4 byte hang so fp32
khoi 64 that: 4.500 bit/tham so, co double quant 4.127
```

Khối 8 số chỉ để tính tay. Trên 1.048.576 trọng số phân phối chuẩn, khối 64, Bài giảng 2 đo được NF4 9,19% so với int4 đều 10,77%; khối 8 số ở đây là số chọn tay, nên đừng so trực tiếp hai con số.

### Bài 12 (Khó) — Đọc log mlx\_lm.lora để phát hiện overfit

Một bạn chạy Lab 10 Bước 4 nhưng tăng `--iters` từ 300 lên 1000, giữ `--batch-size 4`, 300 mẫu train, và đặt `--steps-per-eval 100`. Log dưới đây là số giả lập (khuôn dòng giả định, xem chú thích trong code). (a) Mỗi bước tương ứng bao nhiêu epoch? Bước 300 và bước 1000 là epoch thứ mấy? (b) Val loss thấp nhất ở bước nào? Từ đó tới bước 1000, val loss tăng bao nhiêu lần? (c) Train loss ở bước 1000 là 0,001. Điều đó nói gì? (d) Nên dùng adapter của bước nào, và lần sau chạy thế nào để lấy được nó? (e) Vì sao không được sửa bằng cách tăng r?

Gợi ý. epoch = iters × batch / số mẫu (Bài giảng 2, mục 8). So train và val ở cùng bước; dấu hiệu overfit là train còn giảm trong khi val đã tăng (`s8_overfit.py`).

Lời giải.

(a) Mỗi bước dùng 4 mẫu, nên 1 epoch = 300 / 4 = 75 bước. Bước 300 là hết epoch 4 (đúng cấu hình gốc của Lab 10: 300 × 4 = 1.200 mẫu, 4 epoch). Bước 1000 là 13,3 epoch.

(b) Val thấp nhất 0,081 ở bước 300. Tới bước 1000, val lên 0,183, gấp 2,26 lần.

(c) Model đã học thuộc gần như từng token của 300 câu trả lời mẫu. Khoảng cách val − train tăng đều từ 0,016 ở bước 100 lên 0,182 ở bước 1000: đúng hình ảnh của `s8_overfit.py` trong Bài giảng 2, nơi train loss giảm mãi còn val loss tốt nhất ở bước 800 rồi tăng lại.

(d) Adapter ở bước 300. Lần sau đặt `--iters 300`, hoặc chạy dài nhưng lưu adapter theo mốc (mlx\_lm.lora có cờ `--save-every`, kiểm tên bằng `mlx_lm.lora -h`) rồi chọn mốc có val loss thấp nhất. Chấm 50 câu cho mốc đó, không cho mốc cuối.

(e) Overfit nghĩa là model đã quá đủ sức chứa so với 300 mẫu; tăng r chỉ cho thêm sức chứa để học thuộc. Bài giảng 2 khuyên giảm số bước hoặc thêm dữ liệu, đừng tăng r.

```python
# b12_log.py — đọc log kiểu mlx_lm.lora, tìm bước val loss thấp nhất và dấu hiệu overfit
# LOG dưới đây là SỐ GIẢ LẬP; khuôn dòng giả định ("Iter N: Train loss X, ..." / "Iter N: Val loss X, ...").
# Kiểm khuôn với log thật của bạn trước khi dùng; parser chỉ cần "Iter N:" và "Train loss" / "Val loss".
import re
LOG = """Iter 1: Val loss 2.412, Val took 3.1s
Iter 50: Train loss 0.631, Learning Rate 1.000e-04
Iter 100: Train loss 0.142, Learning Rate 1.000e-04
Iter 100: Val loss 0.158, Val took 3.0s
Iter 150: Train loss 0.071, Learning Rate 1.000e-04
Iter 200: Train loss 0.048, Learning Rate 1.000e-04
Iter 200: Val loss 0.089, Val took 3.0s
Iter 250: Train loss 0.031, Learning Rate 1.000e-04
Iter 300: Train loss 0.022, Learning Rate 1.000e-04
Iter 300: Val loss 0.081, Val took 3.0s
Iter 400: Train loss 0.011, Learning Rate 1.000e-04
Iter 400: Val loss 0.094, Val took 3.0s
Iter 600: Train loss 0.004, Learning Rate 1.000e-04
Iter 600: Val loss 0.127, Val took 3.0s
Iter 800: Train loss 0.002, Learning Rate 1.000e-04
Iter 800: Val loss 0.161, Val took 3.0s
Iter 1000: Train loss 0.001, Learning Rate 1.000e-04
Iter 1000: Val loss 0.183, Val took 3.0s"""
N_TRAIN, BATCH = 300, 4

train, val = {}, {}
for line in LOG.splitlines():
    m = re.match(r"Iter (\d+): (Train|Val) loss ([\d.]+)", line)
    if m:
        (train if m.group(2) == "Train" else val)[int(m.group(1))] = float(m.group(3))
best = min(val, key=val.get)
print(f"val loss thap nhat {val[best]:.3f} o buoc {best} = epoch {best * BATCH / N_TRAIN:.1f}")
last = max(val)
print(f"buoc cuoi {last} = epoch {last * BATCH / N_TRAIN:.1f}: train {train[last]:.3f}, val {val[last]:.3f}, "
      f"val/train = {val[last] / train[last]:.0f} lan, val tang {val[last] / val[best]:.2f} lan so voi tot nhat")
for t in sorted(val):
    if t in train:
        print(f"  buoc {t:4d} (epoch {t * BATCH / N_TRAIN:4.1f}): train {train[t]:.3f}  val {val[t]:.3f}  khoang cach {val[t] - train[t]:+.3f}")
```

Kết quả (đã chạy):

```bash
val loss thap nhat 0.081 o buoc 300 = epoch 4.0
buoc cuoi 1000 = epoch 13.3: train 0.001, val 0.183, val/train = 183 lan, val tang 2.26 lan so voi tot nhat
  buoc  100 (epoch  1.3): train 0.142  val 0.158  khoang cach +0.016
  buoc  200 (epoch  2.7): train 0.048  val 0.089  khoang cach +0.041
  buoc  300 (epoch  4.0): train 0.022  val 0.081  khoang cach +0.059
  buoc  400 (epoch  5.3): train 0.011  val 0.094  khoang cach +0.083
  buoc  600 (epoch  8.0): train 0.004  val 0.127  khoang cach +0.123
  buoc  800 (epoch 10.7): train 0.002  val 0.161  khoang cach +0.159
  buoc 1000 (epoch 13.3): train 0.001  val 0.183  khoang cach +0.182
```

Với Lab 10 thật, đáp án rất đều nên train loss xuống dưới 0,1 là bình thường (Kết quả kỳ vọng của Lab 10). Dấu hiệu cần dừng không phải train loss thấp, mà là val loss bắt đầu tăng.

### Bài 13 (Khó) — Đọc bảng chấm 50 câu trước và sau fine-tune

`grade.py` của Lab 10 in bảng dưới cho Mac (số giả lập theo đúng khuôn của script, không phải điểm của model nào):

| Lúc | Đúng định dạng | Đúng cả 4 | NGÀY | GIỜ | ĐỊA ĐIỂM | NGƯỜI |
| --- | --- | --- | --- | --- | --- | --- |
| trước | 18/50 | 12/50 | 38 | 25 | 44 | 45 |
| sau | 49/50 | 41/50 | 49 | 42 | 50 | 50 |

So từng câu ở cột "đúng cả 4": 31 câu từ sai thành đúng, 2 câu từ đúng thành sai. Chấm tay 10 câu đầu của file "sau": người cho đạt (1, 1, 1, 0, 1, 1, 1, 1, 0, 1), máy (đúng cả 4) cho (0, 1, 1, 0, 1, 1, 1, 1, 1, 1).

(a) Tính mức tăng của từng cột theo điểm phần trăm. Cột nào còn sai nhiều nhất sau fine-tune? (b) Trước fine-tune, NGÀY đúng 38 câu mà "đúng cả 4" chỉ 12. Vì sao chênh nhiều thế? (c) Tính khoảng tin cậy 95% của mức tăng "đúng cả 4" bằng bootstrap theo cặp câu. (d) Hai câu từ đúng thành sai có phải dấu hiệu quên không? Làm gì với chúng? (e) Tính Cohen κ giữa người và máy trên 10 câu chấm tay. Hai câu lệch có thể do đâu? (f) Đề xuất một thay đổi dữ liệu cho lần train sau.

Gợi ý. Một câu chỉ "đúng cả 4" khi đúng định dạng và đúng cả 4 trường (`grade.py`). Bootstrap như `s9_eval.py`: lấy lại 50 câu có hoàn lại, giữ cặp trước/sau của cùng một câu. κ = (p\_o − p\_e) / (1 − p\_e).

Lời giải.

(a) Định dạng +62 điểm (36% → 98%), đúng cả 4 +58 (24% → 82%), NGÀY +22, GIỜ +34, ĐỊA ĐIỂM +12, NGƯỜI +10. GIỜ còn sai 8 câu, nhiều nhất; đúng như Lab 10 dự đoán, vì phải đổi "8 giờ rưỡi tối" thành 20:30.

(b) "Đúng cả 4" đòi cả định dạng, mà trước fine-tune chỉ 18 câu đúng định dạng: model trích được nội dung nhưng viết sai khuôn (`**Ngày:**`, thêm câu dẫn). Đây là lý do `grade.py` chấm cả hai thước đo; bảng "gia\_truoc" của Lab 10 cho thấy trường hợp cực đoan 0% định dạng mà 33 câu đúng từng trường.

(c) Xem dòng "(b)" thứ hai trong kết quả code. Chênh lệch +58 điểm, khoảng tin cậy 95% \[+42, +74\]. Khoảng không chứa 0, nên cải thiện là thật. Khoảng rộng 32 điểm, giống ví dụ của Bài giảng 2: với 50 câu, chỉ mức tăng lớn mới phân biệt được với nhiễu.

(d) Có thể, nhưng hai câu chưa đủ để kết luận. Đọc từng câu, xem lỗi nằm ở trường nào (thường là GIỜ), và ghi vào README như Lab 10 yêu cầu. Muốn kiểm việc quên ở việc cũ, Bài giảng 2 khuyên thêm vài câu tổng quát ngoài chủ đề vào tập chấm và đếm số câu từ đúng thành sai.

(e) Xem dòng "(c)" trong kết quả code. Người đúng 8, máy đúng 8, lệch 2 câu: p\_o = 0,8; p\_e = 0,8 × 0,8 + 0,2 × 0,2 = 0,68; κ = 0,12 / 0,32 = 0,375. Đồng ý 80% nghe cao, nhưng sau khi trừ phần trùng do may chỉ còn 0,375, vì cả hai đều cho đạt phần lớn câu. Hai câu lệch: câu 1 người cho đạt, máy cho trượt (ví dụ model thêm một dòng chữ thừa: regex định dạng của `grade.py` đánh trượt, người vẫn dùng được); câu 9 máy cho đạt, người cho trượt (ví dụ giờ sai nhưng đáp án trong file cũng sai, đúng khả năng Lab 10 Bước 7 nêu). Ghi vào README ai đúng ở từng câu.

(f) Lỗi tập trung ở GIỜ buổi chiều và tối, nên thêm mẫu có "rưỡi", "chiều", "tối" và kiểu "21h30", rồi kiểm tay nhãn của chúng trước khi train. Giữ 50 câu test cũ để so được với lần này.

```python
# b13_bang_cham.py — đọc bảng chấm 50 câu trước/sau fine-tune (SỐ GIẢ LẬP theo khuôn grade.py của Lab 10)
import numpy as np
n = 50
bang = {"truoc": {"dinh_dang": 18, "dung_het": 12, "NGAY": 38, "GIO": 25, "DIA DIEM": 44, "NGUOI": 45},
        "sau":   {"dinh_dang": 49, "dung_het": 41, "NGAY": 49, "GIO": 42, "DIA DIEM": 50, "NGUOI": 50}}
for k in bang["truoc"]:
    a, b = bang["truoc"][k], bang["sau"][k]
    print(f"(a) {k:9s}: truoc {a:2d}/50 ({a / n:4.0%}) -> sau {b:2d}/50 ({b / n:4.0%}) | {100 * (b - a) / n:+5.0f} diem | con sai {n - b}")

# (b) từng câu (1 = đúng cả 4): 12 câu đúng trước; sau: 31 câu sai -> đúng, 2 câu đúng -> sai
truoc = np.array([1] * 12 + [0] * 38)
sau = truoc.copy(); sau[12:43] = 1; sau[:2] = 0
print(f"(b) dung het: truoc {truoc.sum()}, sau {sau.sum()} | tot len {int(((sau == 1) & (truoc == 0)).sum())}, "
      f"xau di {int(((sau == 0) & (truoc == 1)).sum())}")
rng = np.random.default_rng(0)
idx = rng.integers(0, n, (10000, n))                   # bootstrap theo cặp câu như s9_eval.py
diff = sau[idx].mean(1) - truoc[idx].mean(1)
lo, hi = np.percentile(diff, [2.5, 97.5])
print(f"(b) chenh lech {sau.mean() - truoc.mean():+.0%}, khoang tin cay 95% [{lo:+.0%}, {hi:+.0%}]")

# (c) chấm tay 10 câu đầu của file sau: người và máy (1 = dùng được ngay / đúng cả 4)
nguoi = np.array([1, 1, 1, 0, 1, 1, 1, 1, 0, 1])
may   = np.array([0, 1, 1, 0, 1, 1, 1, 1, 1, 1])
p_o = (nguoi == may).mean()
p_e = nguoi.mean() * may.mean() + (1 - nguoi.mean()) * (1 - may.mean())
print(f"(c) nguoi dung {nguoi.sum()}, may dung {may.sum()}, khac {int((nguoi != may).sum())} cau | "
      f"p_o {p_o:.2f}, p_e {p_e:.2f}, kappa {(p_o - p_e) / (1 - p_e):.3f}")
```

Kết quả (đã chạy):

```bash
(a) dinh_dang: truoc 18/50 ( 36%) -> sau 49/50 ( 98%) |   +62 diem | con sai 1
(a) dung_het : truoc 12/50 ( 24%) -> sau 41/50 ( 82%) |   +58 diem | con sai 9
(a) NGAY     : truoc 38/50 ( 76%) -> sau 49/50 ( 98%) |   +22 diem | con sai 1
(a) GIO      : truoc 25/50 ( 50%) -> sau 42/50 ( 84%) |   +34 diem | con sai 8
(a) DIA DIEM : truoc 44/50 ( 88%) -> sau 50/50 (100%) |   +12 diem | con sai 0
(a) NGUOI    : truoc 45/50 ( 90%) -> sau 50/50 (100%) |   +10 diem | con sai 0
(b) dung het: truoc 12, sau 41 | tot len 31, xau di 2
(b) chenh lech +58%, khoang tin cay 95% [+42%, +74%]
(c) nguoi dung 8, may dung 8, khac 2 cau | p_o 0.80, p_e 0.68, kappa 0.375
```

Số của bạn sẽ khác. Khi viết README, đặt điểm "trước" và "sau" cạnh nhau, ghi khoảng tin cậy, số câu xấu đi, và κ của phần chấm tay; một con số trung bình đứng riêng không đủ để tin.

### Lỗi thường gặp

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| Model chạy không báo lỗi nhưng nói lan man, lẫn vai, không dừng; adapter vừa train trông như không có tác dụng | Sai chat template lúc chạy: `TEMPLATE` tự viết trong Modelfile, template của họ khác (thẻ Gemma thành 22 token chữ thường với Qwen), hoặc tokenize với cờ tắt special token (7 token thành 17) | Dùng template nằm trong file model (`apply_chat_template`, `--jinja` của llama-server); xem template Ollama đang dùng bằng `ollama show --modelfile`; template lúc chạy phải trùng lúc train (Bài 5) |
| Sau fine-tune, model viết đúng 4 dòng rồi viết tiếp, lặp dòng; API trả `finish_reason: "length"` | Chuỗi train tự ghép thiếu `<\|im_end\|>` sau câu trả lời, nên phần tính loss không có token dừng 151645 và model không học được chỗ dừng | Đừng tự ghép chuỗi: dùng `apply_chat_template` hoặc để TRL, mlx-lm áp template; kiểm phần tính loss của một mẫu (`--dry_run`) có `<\|im_end\|>` (Bài 5) |
| Train loss thấp và giảm nhanh ngay từ đầu, nhưng câu trả lời không tốt hơn; `--dry_run` cho thấy phần tính loss gồm cả system và câu user | Quên `--mask-prompt` (mlx\_lm mặc định tính mọi token); đưa file `messages` vào TRL mà không bật `assistant_only_loss` | mlx: thêm `--mask-prompt`; TRL: dùng dữ liệu prompt/completion như `data/trl/` (chỉ tính loss trên completion). Chỉ so hai log loss khi cùng cách che (Bài 6) |
| `CUDA out of memory` khi QLoRA trên RTX 5060, dù model 4 bit chỉ cỡ 1 GiB | Activation tăng theo batch × độ dài chuỗi: để `max_length` mặc định 1024 của SFTConfig thay vì 256, batch 8, hoặc tắt gradient checkpointing; Ollama còn giữ VRAM | `max_length=256` như `qlora_train.py`; giảm `per_device_train_batch_size`, tăng `gradient_accumulation_steps` để giữ batch hiệu dụng; giữ `gradient_checkpointing=True`; `ollama stop` trước khi train (Bài 8) |
| Loss train gần như không giảm sau vài chục bước | Dùng lr mặc định 2e-5 của SFTConfig (dành cho full fine-tune) cho LoRA; hoặc tăng r mà giữ α nên α/r nhỏ đi | lr khoảng 1e-4 đến 2e-4 (Lab 10 dùng 2e-4 trên PC, 1e-4 trên Mac); đổi r thì đổi α theo (Bài 9) |
| Val loss tăng trong khi train loss vẫn giảm; model làm tốt việc mới nhưng một số câu từng đúng thành sai | Train quá mạnh trên tập nhỏ: quá nhiều epoch (1000 bước × 4 mẫu trên 300 mẫu là 13,3 epoch), lr cao hơn khoảng khuyên dùng | Chọn mốc có val loss thấp nhất, giảm số bước hoặc thêm dữ liệu, không tăng r; thêm câu tổng quát vào tập chấm và đếm câu từ đúng thành sai (Bài 12, 13) |
| Hỏi một câu thì model viết thêm vài câu hỏi khác hoặc nói tiếp tới `max_tokens` | Tải bản base (ví dụ `Qwen2.5-7B`), chưa post-train nên không biết theo chỉ dẫn và hiếm khi sinh `<\|im_end\|>` sau câu trả lời | Tải bản Instruct (`Qwen2.5-7B-Instruct`); model card Qwen2.5-7B khuyên không dùng bản base để chat (Câu 2) |
| `ollama ps` ghi CPU, `eval rate` chỉ vài chục tok/s, hoặc nạp model thì hết bộ nhớ | File GGUF cộng KV cache và phần chừa vượt 8 GB: ví dụ Qwen2.5-7B Q8\_0 7,53 GiB; ước bằng N × 4 bit / 8 nên quá thấp | Chọn Q4\_K\_M (7B ước 4,34 GiB); đọc dung lượng trên trang Files, chừa khoảng 2 GiB; với model nhỏ, đừng nhân 4,5 bit mà xem file thật (Bài 2, 3) |
| Lỗi khi đệm batch vì tokenizer không có pad token; hoặc sau khi tự đặt pad bằng token dừng, model fine-tune không biết dừng | Tokenizer thiếu `pad_token`; đặt vội pad = token dừng thì token dừng có thể bị che -100 cùng phần đệm, vì vị trí đệm bị bỏ khỏi loss | In `tok.pad_token` trước khi train. Qwen2.5 có sẵn pad `<\|endoftext\|>` (id 151643), khác token dừng `<\|im_end\|>` của bản Instruct, nên không cần tự đặt; model khác nếu thiếu pad thì đặt một token khác token dừng |
| tok/s đo được lớn hơn trần băng thông | Đọc nhầm dòng prefill (`pp 512`, `prompt eval rate`); hoặc tính trần bằng file khác file đang chạy (1,12 GB so với 0,99 GB) | Chỉ so `tg 128`, `eval rate`; tính trần bằng `bandwidth.py --file` trên đúng file (Bài 3) |
| Đọc tensor từ `.safetensors` bằng numpy ra số vô nghĩa hoặc sai shape | File lưu BF16 mà numpy không có kiểu này; hoặc tính offset từ đầu file thay vì từ đầu vùng dữ liệu | Đọc 2 byte thành `uint16`, dịch trái 16 bit rồi xem như float32; nhảy tới 8 + N + begin (Bài 1) |
| Model sau khi tự merge adapter trả lời khác lúc chạy adapter riêng | Quên hệ số α/r khi cộng BA vào W (phần adapter bị nhân sai); hoặc merge adapter QLoRA vào bản bf16 thay vì bản NF4 nó đã học trên đó | Dùng `mlx_lm.fuse` hoặc hàm merge của PEFT thay vì tự cộng; so output trước và sau merge trên vài câu; chấm lại 50 câu nếu đổi cách nạp (Bài 10) |

## Câu hỏi tự kiểm tra

Mười hai câu khái niệm, theo thứ tự hai bài giảng: sáu câu đầu về hệ sinh thái model mở (Bài giảng 1), sáu câu sau về SFT, LoRA và đánh giá (Bài giảng 2). Trả lời bằng lời trước, rồi mới xem đáp án mẫu. Đạt khi ý chính đúng, không cần trùng chữ. Các câu này hỏi "vì sao" và không lặp bài tính ở mục Bài tập; con số nào xuất hiện cũng lấy từ hai bài giảng và hai lab của tuần.

### Câu 1. "Open weights" khác "open source" ở đâu? Vì sao OLMo được nêu riêng như một trường hợp khác biệt?

**Đáp án mẫu.** Open weights nghĩa là bạn tải được trọng số và chạy được, nhưng dữ liệu train và code train không được công bố, và giấy phép thường kèm điều kiện. Ví dụ, Llama 3.2 bắt bạn xin phép riêng khi vượt 700 triệu người dùng hoạt động mỗi tháng, bắt ghi "Built with Llama" và đặt "Llama" ở đầu tên model phái sinh. Mở hoàn toàn nghĩa là người khác train lại được: phải có cả dữ liệu, code, log và checkpoint trung gian. OLMo 2 của AI2 làm đúng như vậy. Model card ghi "We are releasing all code, checkpoints, logs, and associated training details", README liệt kê hai bộ dữ liệu pretrain OLMo-mix-1124 và Dolmino-mix-1124, và giấy phép là Apache 2.0. Nhờ đó bạn kiểm được model đã thấy dữ liệu gì, điều không làm được với một model chỉ mở trọng số. Dù model mở theo kiểu nào, giấy phép của model gốc vẫn đi theo adapter bạn train ở Lab 10.

### Câu 2. Bản base và bản Instruct của cùng một model khác nhau ở đâu? Vì sao hỏi bản base một câu thì nó không trả lời rồi dừng?

**Đáp án mẫu.** Hai bản có cùng kiến trúc và cùng `config.json`; khác biệt nằm hoàn toàn ở dữ liệu train. Bản base chỉ được pretrain để nối tiếp văn bản internet, giống GPT của Lab 5. Bản Instruct là bản base được post-train thêm trên các hội thoại đã bọc chat template, nên nó học rằng sau `<|im_start|>assistant` là một câu trả lời, và sau câu trả lời là token 151645 `<|im_end|>`. Bản base hiếm khi thấy `<|im_end|>` đứng sau một câu trả lời trong dữ liệu pretrain, nên nó viết tiếp cho tới `max_tokens`: API trả `finish_reason: "length"` thay vì `"stop"`, và đôi khi nó sinh thêm vài câu hỏi kiểu đề thi. Model card Qwen2.5-7B ghi "We do not recommend using base language models for conversations". Vì vậy, để chat hay làm điểm xuất phát cho Lab 10, bạn chọn bản Instruct.

### Câu 3. Vì sao cộng đồng chuyển từ checkpoint pickle (`torch.save`) sang safetensors? safetensors đảm bảo được điều gì và không đảm bảo được điều gì?

**Đáp án mẫu.** Nạp một file pickle là cho Python dựng lại object theo chỉ dẫn nằm trong file, nên file tải từ người lạ có thể chạy code bất kỳ trên máy bạn. README safetensors ghi pickle là "Unsafe, runs arbitrary code" và nói thư viện ra đời "to remove the need to use pickle on PyTorch". File safetensors chỉ có 8 byte độ dài, một header JSON ghi tên, dtype, shape và offset của từng tensor, rồi đến khối byte thô. Đọc file vì thế chỉ là đọc JSON và chép byte, không có lệnh nào để chạy. Cấu trúc này còn cho hai lợi ích phụ: đọc được header bằng mắt để kiểm dtype và shape trước khi nạp, và nhảy thẳng tới offset để lấy một tensor (lazy loading). Nhưng safetensors chỉ là một túi tensor: nó không đảm bảo trọng số là tốt, và cấu hình, tokenizer, template vẫn nằm ở các file JSON riêng.

### Câu 4. Khi nào dùng safetensors, khi nào dùng GGUF, khi nào dùng MLX?

**Đáp án mẫu.** Ba thứ này là ba cách đóng gói file, không phải ba kiểu lượng tử. safetensors chứa trọng số gốc (thường là bf16) cho PyTorch và Hugging Face. Bạn dùng nó khi train hoặc fine-tune bằng transformers, PEFT, TRL như Lab 10 trên PC, và adapter LoRA sau khi train cũng được lưu thành một file `.safetensors` nhỏ. GGUF gói vào một file cả trọng số đã lượng tử theo từng tensor (Q8\_0, Q4\_K, ...), tokenizer và chat template; llama.cpp và Ollama đọc định dạng này, nên bạn dùng nó để chạy inference trên PC hoặc Mac. MLX dùng lại safetensors cộng thêm khoá `"quantization"` (`group_size`, `bits`) trong `config.json`, dành cho Apple Silicon qua mlx-lm, và là định dạng duy nhất trong ba thứ vừa sinh vừa fine-tune được ngay trên Mac (`mlx_lm.lora`). Quy trình hay gặp là train ở safetensors hoặc MLX, merge adapter vào trọng số, rồi chuyển sang GGUF để chạy bằng Ollama.

### Câu 5. Vì sao chat template sai làm model trả lời kém, dù không có lỗi nào được báo?

**Đáp án mẫu.** Model không nhận danh sách tin nhắn; nó chỉ nhận một dãy token, và ranh giới giữa các lượt được đánh dấu bằng các special token nó đã học lúc post-train. Nếu bạn tokenize mà tắt special token, `<|im_start|>` bị tách thành chữ thường (7 token thành 17), nên model không còn thấy ranh giới lượt và cũng không sinh được token dừng 151645 theo cách đó. Nếu bạn dùng template của họ khác, ví dụ đưa thẻ Gemma cho Qwen, các thẻ chỉ là chữ (22 token), model có thể không dừng hoặc lẫn vai. Nếu quên `add_generation_prompt`, model phải tự đoán lượt sau là của ai. Ở Lab 10, adapter học cách trả lời sau đúng chuỗi của template A; chạy bằng TEMPLATE tự viết khác A thì phần đã học không được kích hoạt đúng. Mọi trường hợp trên vẫn "chạy được", nên cách duy nhất để phát hiện là in chuỗi đã bọc ra mà đọc, như Bước 5 của Lab 9.

### Câu 6. Vì sao token/giây đo được luôn thấp hơn trần băng thông ÷ kích thước file?

**Đáp án mẫu.** Trần giả định decode chỉ làm một việc là đọc toàn bộ trọng số đúng một lần mỗi token, ở đúng băng thông đỉnh của máy. Thực tế có ba khoản cộng thêm. Thứ nhất, băng thông đạt được thấp hơn thông số và dao động: sandbox đo năm lần ra từ 24 đến 46 GB/s. Thứ hai, có phần việc không nhỏ đi theo file: giải nén Q4/Q5, attention, softmax trên 151.936 logit, đọc KV cache; vì vậy file Q4\_K\_M nhỏ hơn F16 2,5 lần mà tg chỉ nhanh hơn 1,5 lần. Thứ ba, với model 0,5–1,5B, chi phí gọi kernel và Python chiếm phần lớn thời gian, nên các trần trên 400 tok/s không bao giờ đạt được, và Lab 9 chỉ kỳ vọng khoảng 30–70% trần. Ngoài ra, bạn có thể tự làm số đo thấp đi: bấm đồng hồ phía client là lẫn thời gian prefill và HTTP vào, nên phải lấy dòng decode (tg128, eval rate).

### Câu 7. SFT dạy model điều gì, và có những gì SFT không dạy được?

**Đáp án mẫu.** SFT không có thuật toán mới: vẫn là cross-entropy trên token kế tiếp của tuần 10, chỉ đổi dữ liệu thành các cặp (prompt, response) đã bọc chat template. Vì vậy thứ nó dạy là bắt chước câu trả lời mẫu: sau `<|im_start|>assistant` thì viết theo định dạng và giọng nào, và dừng bằng `<|im_end|>` ở đâu, như 4 dòng NGÀY, GIỜ, ĐỊA ĐIỂM, NGƯỜI của Lab 10. Model chỉ bắt chước được những gì có trong mẫu: nhãn sai thì nó học sai, và nếu định dạng chỉ xuất hiện cùng system prompt thì nó có thể gắn định dạng với system prompt chứ không với loại câu hỏi. SFT cũng không cho model biết giữa hai câu trả lời đều đúng khuôn, câu nào tốt hơn; đó là việc của RLHF và DPO ở tuần 14. Bài QLoRA thấy 9.209 mẫu OASST1 cho chatbot tốt hơn 450 nghìn mẫu FLAN v2, tức chất lượng mẫu quan trọng hơn số lượng rất nhiều.

### Câu 8. Vì sao khi SFT phải che loss phần prompt? Che như vậy có làm model không đọc được prompt không?

**Đáp án mẫu.** Model không bao giờ phải viết câu hỏi của người dùng, nên tính loss trên prompt là train nó làm một việc vô ích. Tệ hơn, khi prompt dài và câu trả lời ngắn, phần lớn tín hiệu lại đến từ prompt: với 200 token prompt và 20 token trả lời, câu trả lời chỉ chiếm 9,1% loss. Che không làm model mù: forward vẫn chạy trên cả chuỗi, nên prompt vẫn là ngữ cảnh; chỉ nhãn ở các vị trí prompt được đặt thành -100, ở đó gradient bằng 0, và loss chia cho số token còn lại. Ranh giới giữa phần che và phần tính do chat template quyết định, và `<|im_end|>` phải nằm trong phần tính loss thì model mới học được chỗ dừng. Hai công cụ có mặc định khác nhau: mlx\_lm cần `--mask-prompt`, còn TRL tự che với dữ liệu prompt-completion nhưng với dữ liệu messages thì cần `assistant_only_loss=True` và template có `{% generation %}`. Vì vậy luôn in nhãn (hoặc `completion_mask`) của một mẫu ra kiểm trước khi train.

### Câu 9. Vì sao LoRA chỉ train vài phần nghìn tham số mà vẫn học được việc mới? Vì sao khởi tạo B = 0 mà không khởi tạo cả hai ngẫu nhiên?

**Đáp án mẫu.** LoRA dựa trên giả thuyết rằng phần thay đổi ΔW khi fine-tune có hạng nội tại thấp: việc mới chỉ cần chỉnh vài hướng, không cần cả ma trận, nên viết ΔW = BA với r nhỏ là đủ. Bằng chứng là Bảng 6 của bài báo: gắn vào W\_q và W\_v, r = 1 đã đạt 73,4% WikiSQL so với 73,5% ở r = 64. Vì W₀ đóng băng, chỉ A và B phải trả 16 byte mỗi tham số: ma trận 4096 × 4096 có 16.777.216 số, còn LoRA r = 8 chỉ có 65.536. B = 0 làm BA = 0 lúc bắt đầu, nên model xuất phát đúng là model gốc (docs PEFT gọi adapter chưa train là "no-op") thay vì bị cộng thêm một nhiễu ngẫu nhiên phá hành vi đang tốt. Vẫn học được vì chỉ gradient của A bằng 0 ở bước đầu, còn gradient của B khác 0 do A ngẫu nhiên (ví dụ 8 × 8, r = 2: |gA| = 0, |gB| = 5,15, sang bước 2 thì |gA| = 2,35). Nếu đặt cả A và B bằng 0 thì cả hai gradient bằng 0 và model kẹt mãi.

### Câu 10. QLoRA tiết kiệm bộ nhớ ở phần nào và không tiết kiệm ở phần nào? NF4 khác int4 chia đều ở đâu?

**Đáp án mẫu.** LoRA đã bỏ được gradient và m, v của AdamW cho W₀; phần lớn nhất còn lại là bản thân W₀ ở bf16, 2 byte mỗi tham số. QLoRA đánh đúng vào phần đó: lưu W₀ ở NF4, có double quantization còn 4,127 bit mỗi tham số, nên model 7B từ 13,04 GiB xuống khoảng 3,36 GiB. Nó không làm nhỏ adapter (A, B vẫn 16 bit kèm Adam), không làm nhỏ activation (vẫn cần gradient checkpointing và batch nhỏ), và phép tính vẫn chạy bf16 sau khi giải lượng tử; paged optimizer chỉ chống đỉnh bộ nhớ đột ngột chứ không làm phần cố định nhỏ đi. Int4 đối xứng của tuần 12 đặt 15 mức cách đều từ −7 tới 7, trong khi trọng số gần với phân phối chuẩn: dày ở giữa, thưa ở hai đuôi. NF4 đặt 16 mức theo phân vị của N(0, 1), nên mức dày ở nơi có nhiều trọng số, và có số 0 đúng tuyệt đối (8 mức dương, 7 mức âm, cộng số 0). Trên trọng số phân phối chuẩn, NF4 sai 9,2% so với 10,8% của int4 đều; so sánh này hơi thiên về NF4, vì NF4 dùng đủ 16 mức.

### Câu 11. Catastrophic forgetting là gì? LoRA không sửa W₀, vậy nó có còn bị không, và phát hiện bằng cách nào?

**Đáp án mẫu.** Catastrophic forgetting là khi train trên việc mới làm model kém đi ở việc cũ. LoRA không sửa W₀, nên gỡ adapter ra là có lại model gốc nguyên vẹn; nhưng khi adapter đang bật, output vẫn có thể hỏng ở việc cũ, ví dụ ép mọi câu hỏi vào 4 dòng của Lab 10. Muốn phát hiện, thêm vào tập chấm vài câu tổng quát ngoài chủ đề, rồi chạy model gốc và model sau fine-tune trên cùng câu, cùng system prompt và cùng tham số sinh. Đếm số câu từ đúng chuyển thành sai, không chỉ nhìn điểm trung bình: 21 + 16 − 3 = 34/50 là một mức tăng đẹp, nhưng 3 câu xấu đi cần đọc từng câu. Nhớ rằng với 50 câu, khoảng tin cậy của chênh lệch rộng tới 32 điểm, nên một thay đổi 4–6 điểm thường chưa phân biệt được với nhiễu.

### Câu 12. Vì sao chấm bằng regex chưa đủ? Nếu thay bằng LLM-as-judge thì rủi ro là gì?

**Đáp án mẫu.** Regex chỉ kiểm hình thức: đủ 4 dòng, đúng thứ tự, ngày dd/mm/yyyy, giờ hh:mm hợp lệ. Nó sai theo hai chiều. Một mặt, nó cho qua một giờ đúng khuôn nhưng sai nội dung; mặt khác, nó đánh trượt câu đúng nội dung nhưng lệch khuôn, như file giả của Bước 3 có 33 câu đúng từng trường mà 0% đúng định dạng. Vì vậy grade.py tách từng trường để so với đáp án và bạn vẫn phải chấm tay; còn với câu trả lời mở không có khuôn thì regex vô dụng. LLM-as-judge gỡ được giới hạn đó nhưng kém tin ở từng câu: bài QLoRA đo GPT-4 so với người chấm được Kendall τ = 0,43 và Spearman r = 0,55 khi xếp hạng hệ thống, nhưng chỉ Fleiss κ = 0,25 ở mức từng câu. Ngay cả "80% cùng ý" nghe cao cũng chỉ còn κ = 0,59 sau khi trừ phần trùng do may mắn. Giám khảo LLM vì thế đủ dùng để so hai model, chưa đủ để phán từng câu: hãy chấm tay một phần và tính κ trước khi tin nó.

## Nguồn đọc thêm

Tám nguồn dưới đây đã được mở ngày 22/10/2026. Mỗi dòng ghi nên đọc phần nào và phần đó dùng cho câu hỏi nào. README của safetensors không mở được lần này nên không có trong danh sách; Bài giảng 1, mục 3 đã tóm tắt mục Format của nó.

- [Hu và cộng sự, LoRA: Low-Rank Adaptation of Large Language Models (2021)](https://arxiv.org/abs/2106.09685): đọc tóm tắt, mục 4.1 (ΔW = BA, khởi tạo A Gaussian và B = 0, hệ số α/r), mục 7.1 (nên gắn LoRA vào ma trận nào) và mục 7.2 (r tối ưu, chứa Bảng 6). Tóm tắt ghi số tham số train ít hơn 10.000 lần và bộ nhớ GPU giảm 3 lần so với fine-tune GPT-3 175B, không thêm độ trễ lúc chạy. Mục 7 là nơi bài báo kiểm giả thuyết hạng thấp (Câu 9).
- [Dettmers và cộng sự, QLoRA: Efficient Finetuning of Quantized LLMs (2023)](https://arxiv.org/abs/2305.14314): đọc tóm tắt, phần mô tả ba ý NF4, double quantization, paged optimizers, và phụ lục E (16 mức NF4). Sau đó đọc phần so GPT-4 với người chấm (τ, Spearman, Fleiss κ) và phần so OASST1 với FLAN v2. Tóm tắt ghi fine-tune model 65B trên một GPU 48 GB và Guanaco đạt 99,3% mức ChatGPT trên Vicuna sau 24 giờ (Câu 7, 10, 12).
- [Hugging Face TRL, SFT Trainer](https://huggingface.co/docs/trl/sft_trainer): đọc Expected dataset type and format (bốn khuôn dữ liệu), Label shifting and masking, Train on assistant messages only (cần `{% generation %}`, TRL tự vá template cho họ đã biết như Qwen3) và Train on completion only. Mục Train adapters with PEFT ghi lý do dùng lr khoảng 1e-4: chỉ các tham số mới được học (Câu 8).
- [Hugging Face PEFT, LoRA developer guide](https://huggingface.co/docs/peft/developer_guides/lora): đọc Initialization (mặc định A Kaiming-uniform, B bằng 0, adapter chưa train là "no-op"), QLoRA-style training (`target_modules="all-linear"`), Fine grained control over ranks and alpha, và Merge LoRA weights into the base model (`merge_and_unload()` không sửa tại chỗ, phải gán lại biến). Đây là bước cần làm trước khi đổi model sau fine-tune sang GGUF (Câu 4, 9).
- [mlx-lm, LORA.md](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md): đọc Run (kể cả Prompt Masking), Data, Fuse và Memory Issues. Trang ghi rằng nếu `--model` trỏ tới model đã lượng tử thì việc train là QLoRA, `--mask-prompt` chỉ dùng được với dữ liệu chat và completions, và export GGUF của `mlx_lm.fuse` chỉ hỗ trợ một số kiến trúc ở fp16 (Câu 4, 8).
- [Hugging Face Hub, GGUF](https://huggingface.co/docs/hub/gguf): đọc đoạn đầu (GGUF gói cả tensor lẫn metadata, khác safetensors chỉ chứa tensor), mục Viewer for metadata & tensors info (xem metadata ngay trên trang model) và bảng Quantization Types. Bảng ghi Q4\_K là 4,5 bit mỗi trọng số, còn Q4\_0 và Q8\_0 thuộc nhóm "legacy" (Câu 3, 4).
- [ggml-org/llama.cpp, README](https://github.com/ggml-org/llama.cpp): đọc Description (lượng tử từ 1,5 đến 8 bit, Metal trên Apple Silicon, CUDA trên NVIDIA), Supported backends và Quick start. Quick start hiện viết `llama cli -hf ...` và `llama serve -hf ...`, khác tên `llama-cli`, `llama-server` trong bài giảng, nên làm theo `--help` của bản bạn cài. Sau khi chạy, so tg đo được với trần băng thông ÷ kích thước file (Câu 4, 6).
- [AI2, model card OLMo-2-0425-1B-Instruct](https://huggingface.co/allenai/OLMo-2-0425-1B-Instruct) và [README OLMo](https://github.com/allenai/OLMo): trong model card, đọc Model description (câu "We are releasing all code, checkpoints, logs, and associated training details", chuỗi SFT Tülu 3, DPO, RLVR), Intermediate Checkpoints và License and use (Apache 2.0). Trong README, đọc Pretraining (Stage 1 dùng OLMo-mix-1124, Stage 2 dùng Dolmino-mix-1124, checkpoint ít nhất mỗi 1000 bước, lệnh để tái tạo). README ghi repo này đã cũ và trỏ sang OLMo-core cho các bản mới (Câu 1).
