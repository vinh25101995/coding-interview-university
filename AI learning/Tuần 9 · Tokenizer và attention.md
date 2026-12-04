# Tuần 9 — Tokenizer và trực giác attention

## Tổng quan tuần 9

Tuần này bạn tự viết một tokenizer BPE cấp byte (Lab 4) và dựng hình dung về attention. Đây là hai mảnh cuối trước khi code GPT ở tuần 10: tokenizer biến văn bản thành dãy số, attention là phép tính trung tâm xử lý dãy số đó.

### Mục tiêu đo được (cuối tuần)

- Tính tay được byte UTF-8 của một chữ tiếng Việt có dấu, và giải thích vì sao "Việt" có thể là 6 hoặc 8 byte (NFC và NFD).
- Chạy tay 3 lượt BPE trên một chuỗi 11 ký tự, ra đúng dãy token sau mỗi lượt.
- Code tokenizer của mình đạt `decode(encode(x)) == x` trên 1.000/1.000 câu tiếng Việt.
- Có bảng số token 10 cặp đoạn văn Việt–Anh qua 3 tokenizer, kèm tỉ lệ token Việt/Anh cho từng tokenizer.
- Tính tay đầy đủ một attention 3 token, d = 2 (QKᵀ, chia √d, mask, softmax, nhân V), khớp kết quả PyTorch đến 4 chữ số thập phân.
- Viết đúng shape của mọi tensor trong một khối attention nhiều head với (B, T, C) cho trước.

### Kiến thức cần có

- **Tuần 7 (Lab 3)**: mô hình ngôn ngữ mức ký tự, embedding, softmax, negative log-likelihood. Tuần này thay "ký tự" bằng "token".
- **Tuần 8**: LayerNorm, khởi tạo trọng số, activation bão hoà. Ý "giữ phương sai quanh 1" quay lại khi giải thích vì sao chia √d.
- **Python**: `dict`, `list`, `bytes`, `str.encode`. **NumPy / PyTorch**: phép nhân ma trận `@`, `.T`, `softmax`, broadcasting.

### Bản đồ khái niệm

| Khái niệm | Học ở | Dùng lại ở đâu |
| --- | --- | --- |
| Unicode, UTF-8, NFC/NFD | Bài giảng 1 | Chuẩn hoá dữ liệu Lab 5; mọi pipeline dữ liệu tiếng Việt |
| BPE (đếm cặp, gộp cặp) | Bài giảng 1, Lab 4 | Tokenizer cho GPT Lab 5; fine-tune tuần 14–15 |
| Regex tách từ, special token | Bài giảng 1, Lab 4 | Chat template (`<\|im_start\|>`…), dữ liệu SFT ở chặng 3 |
| Kích thước vocab | Bài giảng 1 | Đếm tham số embedding tuần 10; chi phí API, độ dài context |
| Trung bình có trọng số, Q/K/V | Bài giảng 2 | Hàm attention Lab 5 (Cổng 2: viết lại trong 30 phút) |
| Chia √d, causal mask | Bài giảng 2 | Lab 5; FlashAttention và KV cache ở chặng 3 |
| Multi-head, shape (B, T, C) | Bài giảng 2 | Lab 5; GQA/MQA của LLM hiện đại ở chặng 3 |

### Lịch 4 buổi

**Lưu ý thứ tự**: giáo án đặt attention ở buổi 1. Vì vậy **buổi 1 đọc Bài giảng 2 (attention)**, buổi 2–3 đọc Bài giảng 1 (tokenizer). Thứ tự trong tab giữ tokenizer trước vì Lab 4 nằm ở đó.

| Buổi | Nội dung | Nguồn chính | Sản phẩm | Giờ |
| --- | --- | --- | --- | --- |
| 1 | Trực giác attention, Q/K/V, shape | [3Blue1Brown chương 5](https://www.3blue1brown.com/lessons/gpt) và [chương 6](https://www.3blue1brown.com/lessons/attention); **Bài giảng 2** của tab này | Sơ đồ vẽ tay một khối Transformer có shape từng tensor; 1 trang viết bằng lời về Q, K, V; bài tính tay 3 token khớp PyTorch | 3 |
| 2 | Unicode, UTF-8, BPE | [Karpathy — Let's build the GPT Tokenizer](https://www.youtube.com/watch?v=zduSFxRajkE), nửa đầu; Bài giảng 1 mục 1–4 | `get_stats`, `merge`; BPE 500 lượt gộp trên \~1 MB tiếng Việt; 20 merge đầu tiên in ra | 3 |
| 3 | encode/decode, regex, special token | Video Karpathy nửa sau; Bài giảng 1 mục 5–7; [minbpe](https://github.com/karpathy/minbpe) | **Lab 4**: tokenizer hoàn chỉnh, `save/load`, test 1.000/1.000 câu | 3 |
| 4 | Đo và so sánh | Không có nguồn mới; Bài giảng 1 mục 8 | Bảng 10 cặp Việt–Anh × 3 tokenizer; làm phần Bài tập và Tự kiểm tra | 3 |

Máy dùng: mọi code tuần này chạy được trên **MacBook M3 hoặc PC**, chỉ cần CPU. Train BPE 500 lượt trên 1 MB bằng Python thuần mất khoảng 1–3 phút (ước tính từ số đo 28–30 giây trên tệp 258 KB). Không cần GPU cho tuần này.

### Mốc xem video

Video Karpathy dài khoảng 2 giờ 13 phút. Mốc dưới đây lấy từ mục lục chương trong phần mô tả [video](https://www.youtube.com/watch?v=zduSFxRajkE), dùng để chia việc xem cho buổi 2–3.

| Buổi | Mốc | Nội dung | Cách xem |
| --- | --- | --- | --- |
| 2 | 00:00–14:56 | Giới thiệu, các lỗi lạ của LLM do tokenizer, thử web app tiktokenizer | Chép danh sách lỗi; tự dán một câu tiếng Việt vào tiktokenizer |
| 2 | 14:56–22:47 | Chuỗi trong Python, code point, UTF-8/16/32 | Đối chiếu Bài giảng 1 mục 2–3 |
| 2 | 22:47–23:50 | Ý tưởng bỏ hẳn tokenizer | Xem lướt |
| 2 | 23:50–42:47 | BPE trên `aaabdaaabac`, code đếm cặp, gộp cặp, vòng lặp train | Gõ theo; đối chiếu mục 4 |
| 3 | 42:47–57:36 | Decode, rồi encode | Gõ theo |
| 3 | 57:36–1:25:28 | Regex tách trước, tiktoken, `encoder.py` của GPT-2, special token | Không cần thuộc pattern; lướt phần `encoder.py` |
| 3 | 1:25:28–1:28:42 | Bài tập minbpe | Đây chính là Lab 4 |
| 3 | 1:28:42–1:43:27 | Thư viện SentencePiece (dùng train vocab Llama 2) | Tuỳ chọn |
| 3 | 1:43:27–1:48:11 | Chọn kích thước vocab | Xem kỹ; đối chiếu mục 8 |
| 4 (tuỳ chọn) | 1:51:41–2:10:20 | Giải thích các lỗi lạ của LLM bằng tokenizer | Xem sau khi có bảng 10 cặp Việt–Anh |

**Khi xem 3Blue1Brown chương 6 (buổi 1)**: video đặt query theo cột và key theo hàng, nên softmax chạy theo từng cột ([bài viết kèm video](https://www.3blue1brown.com/lessons/attention) ghi rõ "column by column"). Bài giảng 2 và code PyTorch làm ngược lại: query theo hàng, softmax theo hàng (`dim=-1`). Hai cách là một, chỉ chuyển vị; đừng chép quy ước cột của video vào code.

## Bài giảng 1 — Tokenizer: từ chữ đến token

Một LLM không đọc chữ. Nó đọc một dãy số nguyên, mỗi số là một **token** trong từ điển (vocab) cố định. Tokenizer là bộ chuyển văn bản ↔ dãy số, và nó được train riêng, trước model. Nhiều lỗi "kỳ lạ" của LLM (đếm sai chữ cái, tính số dài kém, tiếng Việt đắt hơn) bắt nguồn từ đây.

Toàn bộ đường đi của một câu qua tokenizer kiểu GPT-4 (bước NFC do pipeline tiếng Việt của bạn thêm vào; tiktoken không tự chuẩn hoá):

```mermaid
flowchart LR
    A["Văn bản"] --> B["Chuẩn hoá NFC"]
    B --> C["Regex cắt thành mẩu"]
    C --> D["Mỗi mẩu thành byte UTF-8"]
    D --> E["Áp các phép gộp BPE theo thứ tự đã học"]
    E --> F["Dãy id token"]
    F --> G["Model"]
```

### 1. Vì sao không dùng ký tự hay từ

**Vì sao cần**: model phải có một từ điển hữu hạn, và mỗi bước sinh chỉ ra một mục trong từ điển đó. Chọn "đơn vị" sai thì hoặc dãy quá dài, hoặc từ điển quá lớn.

**Trực giác**: hãy hình dung bạn gửi điện tín tính tiền theo số ký hiệu. Dùng bảng chữ cái thì rẻ bảng nhưng điện dài. Dùng một ký hiệu cho mỗi từ thì điện ngắn nhưng bảng mã dày cả cuốn từ điển, và gặp từ mới là bó tay. Tokenizer tìm điểm giữa: mảnh từ hay gặp thành một ký hiệu, mảnh hiếm thì ghép từ mảnh nhỏ.

**Ví dụ số**: câu "Tôi yêu Việt Nam." có 17 ký tự và 4 từ.

| Cách cắt | Số đơn vị cho câu này | Cỡ từ điển cần có | Vấn đề |
| --- | --- | --- | --- |
| Ký tự (Unicode) | 17 | \~150.000 ký tự Unicode | Dãy dài; mỗi bước attention tốn chi phí theo T² |
| Từ (tách theo dấu cách) | 4–5 | Hàng triệu (tên riêng, lỗi gõ, số, code) | Từ chưa thấy thành `<UNK>`, mất thông tin |
| Byte | 21 | 256 | Dãy còn dài hơn ký tự với tiếng Việt |
| Token BPE (o200k\_base) | 6 | 200.019 | Cần train tokenizer; phụ thuộc dữ liệu train |

Con số 6 token là kết quả chạy thật ở mục 9: `['T', 'ôi', ' yêu', ' Việt', ' Nam', '.']`.

**Liên hệ LLM**: GPT-2 đến GPT-5.x, Llama, Gemma đều dùng token dưới-từ (subword). Context "1 triệu token" của Gemini hay giới hạn output của Claude đều đếm bằng đơn vị này, không phải bằng chữ.

### 2. Unicode: mỗi ký tự là một số (code point)

**Vì sao cần**: máy chỉ lưu số. Unicode là bảng gán cho mỗi ký tự của mọi ngôn ngữ một số duy nhất, gọi là **code point**, viết dạng `U+` và hệ 16.

**Trực giác**: Unicode giống số nhà trên một con phố dài \~1,1 triệu số. Chữ Latin cơ bản ở đầu phố (`V` = U+0056 = 86). Chữ Việt có hai dấu nằm ở khối "Latin Extended Additional" U+1E00–U+1EFF.

**Ví dụ số**: trong Python, `ord("ệ")` = 7879 = 0x1EC7, `chr(7879)` = `"ệ"`. Nhưng "ệ" còn viết được theo cách thứ hai: `e` (U+0065) + dấu nặng rời (U+0323) + dấu mũ rời (U+0302). Trên màn hình hai cách trông y hệt nhau.

| Dạng | Tên | "Việt" gồm các code point |
| --- | --- | --- |
| NFC | Dựng sẵn (composed) | U+0056 U+0069 **U+1EC7** U+0074 — 4 code point |
| NFD | Tách dấu (decomposed) | U+0056 U+0069 **U+0065 U+0323 U+0302** U+0074 — 6 code point |

Văn bản gõ bằng Unikey thường là NFC. Văn bản copy từ macOS (tên tệp), một số PDF và bộ gõ cũ có thể là NFD. Hai dạng **không bằng nhau** khi so sánh chuỗi.

**Liên hệ LLM**: dữ liệu lẫn NFC và NFD làm cùng một chữ thành hai dãy token khác nhau. Model phải học hai lần, và dạng NFD còn tốn token hơn (mục 3). Vì vậy bước đầu của mọi pipeline tiếng Việt là `unicodedata.normalize("NFC", text)`.

### 3. UTF-8: code point thành byte

**Vì sao cần**: ổ đĩa và mạng truyền byte (số 0–255), không truyền code point (đến \~1,1 triệu). UTF-8 là cách mã hoá code point thành 1–4 byte, chiếm phần lớn web hiện nay.

**Trực giác**: ký tự ASCII (tiếng Anh) gọn nhất, 1 byte. Ký tự càng "xa" đầu bảng càng tốn byte. Byte đầu cho biết ký tự dài mấy byte; các byte sau luôn bắt đầu bằng bit `10`.

| Khoảng code point | Số byte | Mẫu bit | Ví dụ tiếng Việt |
| --- | --- | --- | --- |
| U+0000–U+007F | 1 | `0xxxxxxx` | a, b, V, dấu cách |
| U+0080–U+07FF | 2 | `110xxxxx 10xxxxxx` | à, ô, đ (U+0111), ư (U+01B0) |
| U+0800–U+FFFF | 3 | `1110xxxx 10xxxxxx 10xxxxxx` | ệ, ạ, ộ, ữ (khối U+1Exx) |
| U+10000–U+10FFFF | 4 | `11110xxx 10xxxxxx 10xxxxxx 10xxxxxx` | emoji |

**Ví dụ số tính tay — mã hoá "ệ" (U+1EC7)**:

1. 0x1EC7 nằm trong U+0800–U+FFFF, nên cần 3 byte.
2. Viết 16 bit: 1EC7 = `0001 1110 1100 0111`.
3. Cắt thành 4 + 6 + 6 bit: `0001` | `111011` | `000111`.
4. Gắn tiền tố: `1110 0001` = 0xE1 = 225; `10 111011` = 0xBB = 187; `10 000111` = 0x87 = 135.
5. "Việt" NFC = `V`(86) `i`(105) `ệ`(225 187 135) `t`(116) = **6 byte**.

Với NFD: `e` = 101 (1 byte), U+0323 → 204 163, U+0302 → 204 130 (mỗi dấu rời 2 byte). Tổng 1 + 1 + 1 + 2 + 2 + 1 = **8 byte**.

```python
import unicodedata

s = "Việt"
for form in ["NFC", "NFD"]:
    t = unicodedata.normalize(form, s)          # chuẩn hoá về dạng dựng sẵn (NFC) hoặc tách dấu (NFD)
    print(form, "| số code point:", len(t),
          "|", " ".join(f"U+{ord(c):04X}" for c in t))
    b = t.encode("utf-8")                        # chuỗi -> bytes
    print("     byte:", list(b), "| số byte:", len(b))

# Hai chuỗi trông giống hệt nhau nhưng KHÔNG bằng nhau:
a, d = unicodedata.normalize("NFC", s), unicodedata.normalize("NFD", s)
print("NFC == NFD ?", a == d)
print("sau khi chuẩn hoá NFC:", unicodedata.normalize("NFC", d) == a)
```

Kết quả (đã chạy):

```
NFC | số code point: 4 | U+0056 U+0069 U+1EC7 U+0074
     byte: [86, 105, 225, 187, 135, 116] | số byte: 6
NFD | số code point: 6 | U+0056 U+0069 U+0065 U+0323 U+0302 U+0074
     byte: [86, 105, 101, 204, 163, 204, 130, 116] | số byte: 8
NFC == NFD ? False
sau khi chuẩn hoá NFC: True
```

**Liên hệ LLM**: câu "Việt Nam" tốn 4 token cl100k\_base ở dạng NFC nhưng 8 token ở dạng NFD (đo thật). Tiếng Anh gần như 1 byte/ký tự; tiếng Việt trung bình khoảng 1,3 byte/ký tự (tệp thử 197.242 ký tự = 257.669 byte). Đây là gốc thứ nhất của việc tiếng Việt tốn token.

### 4. BPE từng bước

**Vì sao cần**: dãy byte quá dài. Byte Pair Encoding (BPE) nén dãy bằng cách lặp lại một việc đơn giản: tìm cặp liền kề xuất hiện nhiều nhất, thay nó bằng một ký hiệu mới.

**Trực giác**: khi ghi chép nhanh, bạn viết tắt "ng" thành một nét vì nó lặp lại liên tục. BPE làm đúng điều đó, một cách máy móc, và ghi lại thứ tự các phép viết tắt.

**Thuật toán train** (học từ điển):

1. Bắt đầu với dãy byte của văn bản train; vocab = 256 byte (id 0–255).
2. Đếm mọi cặp liền kề `(a, b)`.
3. Lấy cặp có số đếm lớn nhất; cấp id mới `256 + i`.
4. Thay mọi lần xuất hiện của cặp đó bằng id mới; ghi `merges[(a, b)] = 256 + i`.
5. Lặp lại bước 2–4 cho đến khi đủ số lượt gộp = `vocab_size - 256` (hoặc không còn cặp nào lặp lại).

**Ví dụ số tính tay** trên chuỗi `aaabdaaabac` (a = 97, b = 98, c = 99, d = 100):

- **Ban đầu** (11 token): `97 97 97 98 100 97 97 97 98 97 99`.
- **Đếm cặp**: (97,97) = 4, (97,98) = 2, (98,100) = 1, (100,97) = 1, (98,97) = 1, (97,99) = 1. Chú ý "aaa" chứa **hai** cặp (97,97) chồng nhau, nên hai cụm "aaa" cho số đếm 4.
- **Lượt 1**: gộp (97,97) → 256. Quét trái sang phải, "aaa" thành `256 97` (không phải `97 256`). Dãy: `256 97 98 100 256 97 98 97 99` (9 token).
- **Đếm lại**: (256,97) = 2, (97,98) = 2, còn lại đều 1. Hai cặp hoà nhau; `max` của Python chọn cặp gặp trước trong dict, tức (256,97).
- **Lượt 2**: gộp (256,97) → 257. Dãy: `257 98 100 257 98 97 99` (7 token).
- **Lượt 3**: (257,98) = 2 là lớn nhất → 258. Dãy: `258 100 258 97 99` (5 token).

Sau 3 lượt, vocab có 259 mục: token 258 = 256+97+98 = "aa"+"a"+"b" = "aaab". Dãy ngắn từ 11 còn 5 (nén 2,2 lần).

```python
def get_stats(ids):
    """Đếm số lần mỗi cặp token liền kề xuất hiện."""
    counts = {}
    for pair in zip(ids, ids[1:]):
        counts[pair] = counts.get(pair, 0) + 1
    return counts

def merge(ids, pair, idx):
    """Thay mọi lần xuất hiện (không chồng lấn, quét trái -> phải) của pair bằng idx."""
    out, i = [], 0
    while i < len(ids):
        if i < len(ids) - 1 and (ids[i], ids[i + 1]) == pair:
            out.append(idx)
            i += 2
        else:
            out.append(ids[i])
            i += 1
    return out

ids = list("aaabdaaabac".encode("utf-8"))      # 'a'=97, 'b'=98, 'c'=99, 'd'=100
print("ban đầu:", ids, "| độ dài", len(ids))
for step in range(3):
    stats = get_stats(ids)
    pair = max(stats, key=stats.get)             # cặp nhiều nhất; hoà thì lấy cặp gặp trước
    idx = 256 + step                             # id mới bắt đầu từ 256
    ids = merge(ids, pair, idx)
    print(f"lượt {step + 1}: gộp {pair} (đếm {stats[pair]}) -> {idx}:", ids, "| độ dài", len(ids))
```

Kết quả (đã chạy):

```
ban đầu: [97, 97, 97, 98, 100, 97, 97, 97, 98, 97, 99] | độ dài 11
lượt 1: gộp (97, 97) (đếm 4) -> 256: [256, 97, 98, 100, 256, 97, 98, 97, 99] | độ dài 9
lượt 2: gộp (256, 97) (đếm 2) -> 257: [257, 98, 100, 257, 98, 97, 99] | độ dài 7
lượt 3: gộp (257, 98) (đếm 2) -> 258: [258, 100, 258, 97, 99] | độ dài 5
```

**Encode một chuỗi mới** sau khi train: chuyển sang byte, rồi lặp: trong các cặp hiện có, chọn cặp có **id merge nhỏ nhất** (học sớm nhất) và gộp. Dừng khi không còn cặp nào nằm trong `merges`. Không chọn theo số đếm nữa, vì phải tái hiện đúng thứ tự lúc train. **Decode** chỉ là tra `vocab[id]` ra bytes, nối lại, rồi `.decode("utf-8", errors="replace")`.

**Trên tiếng Việt thật**: chạy cùng code 500 lượt trên tệp thử 258 KB (câu báo từ bộ UD\_Vietnamese-COL), máy sandbox CPU mất 30 giây:

| Lượt | Cặp gộp | Token mới | Số đếm |
| --- | --- | --- | --- |
| 1 | (225, 187) | byte E1 BB (nửa đầu của ệ, ộ, ờ…) | 13.027 |
| 2 | (225, 186) | byte E1 BA (nửa đầu của ạ, ả, ấ…) | 6.939 |
| 3 | (110, 103) | `ng` | 6.600 |
| 4 | (32, 116) | `  t ` | 6.116 |
| 7 | (261, 145) | `  đ ` | 3.651 |
| 8 | (110, 104) | `nh` | 3.647 |
| 500 | (300, 267) | ` ội  ` | 48 |

Hai lượt đầu tiên gộp **nửa ký tự**: đúng hai byte đầu UTF-8 của khối U+1Exx ở mục 3. Dãy giảm từ 257.669 byte còn 96.081 token (nén 2,68 lần). Token dài nhất gồm `' được '`, `' có thể'`, `'người d'`: chú ý chúng vắt qua dấu cách, lý do cần mục 6.

**Liên hệ LLM**: tokenizer GPT-2 học 50.000 lượt gộp; cl100k\_base khoảng 100.000; o200k\_base khoảng 200.000. Bảng `merges` chính là "tokenizer" được tải về khi bạn chạy `tiktoken`.

### 5. Byte-level BPE

**Vì sao cần**: BPE cổ điển chạy trên ký tự thì vẫn gặp ký tự lạ (emoji mới, chữ Hán hiếm) và phải trả `<UNK>`. Bắt đầu từ 256 byte thì **mọi chuỗi đều mã hoá được**, không bao giờ có `<UNK>`.

**Trực giác**: 256 byte là bộ "chữ cái" nhỏ nhất đủ viết mọi thứ. Vocab là 256 mục cơ bản cộng các "viết tắt" đã học. Token hiếm bị rã về byte nhưng không mất.

**Ví dụ số**: tokenizer GPT-2 (r50k) không có token cho "ệ". Nó mã hoá "Việt Nam" thành 6 token: `Vi`, `\xe1`, `\xbb`, `\x87`, `t`, `  Nam `. Ba token giữa là 3 byte rời của "ệ". cl100k\_base đã học "ệ" thành 1 token (4 token cả cụm); o200k\_base học luôn `ệt` (3 token).

Hệ quả: một token có thể là **một mảnh UTF-8 không hợp lệ** nếu đứng riêng (như token 256 = E1 BB ở trên). Vì vậy khi decode phải nối bytes của cả dãy rồi mới giải mã, và dùng `errors="replace"` để model sinh dãy hỏng thì ra `�` thay vì làm sập chương trình.

**Liên hệ LLM**: GPT-2, cl100k\_base, o200k\_base đều là byte-level BPE. Báo cáo kỹ thuật Gemma 3 cho biết tokenizer SentencePiece của họ có \~262k mục, dùng "byte-level encoding" và trùng với tokenizer Gemini 2.0. Tokenizer của Claude không được Anthropic công bố chi tiết; cách đo đúng là đọc trường `usage.input_tokens` trong phản hồi API.

### 6. Regex tách từ trước khi BPE (pre-tokenization)

**Vì sao cần**: BPE thuần gộp bất cứ gì hay đi cùng nhau, kể cả qua ranh giới từ: `'người d'`, `'dog.'`, `'dog!'`, `'dog?'` thành các token riêng. Vocab bị phí cho các tổ hợp từ + dấu câu.

**Trực giác**: trước khi viết tắt, ta cắt văn bản thành "mẩu" theo loại ký tự: cụm chữ, cụm số, cụm dấu câu, khoảng trắng. BPE chạy **trong từng mẩu**, không bao giờ gộp qua ranh giới mẩu.

**Ví dụ số** với câu `Năm 2026, tôi đã học 12345 từ!!! I'VE   done it.`:

| Khác biệt | Pattern GPT-2 | Pattern GPT-4 (cl100k) |
| --- | --- | --- |
| Số | `  2026 `, `  12345 ` (cả cụm, kèm dấu cách) | `202`, `6`, `123`, `45` (tối đa 3 chữ số) |
| Viết tắt tiếng Anh | `'`, `VE` (phân biệt hoa thường) | `'VE` (không phân biệt hoa thường) |
| Chữ tiếng Việt | `  tôi `, `  đã ` | giống GPT-2 |

Cắt số thành nhóm 3 chữ số giúp model làm toán ổn hơn: mọi số được biểu diễn theo cùng một kiểu, thay vì "2026" là 1 token còn "2027" là 2 token.

```python
import regex as re          # pip install regex (module re chuẩn không hiểu \p{L})
import tiktoken             # pip install tiktoken

GPT2 = r"""'(?:[sdmt]|ll|ve|re)| ?\p{L}+| ?\p{N}+| ?[^\s\p{L}\p{N}]+|\s+(?!\S)|\s+"""
GPT4 = r"""'(?i:[sdmt]|ll|ve|re)|[^\r\n\p{L}\p{N}]?+\p{L}+|\p{N}{1,3}| ?[^\s\p{L}\p{N}]++[\r\n]*|\s*[\r\n]|\s+(?!\S)|\s+"""
s = "Năm 2026, tôi đã học 12345 từ!!! I'VE   done it."
print("GPT-2:", re.findall(GPT2, s))
print("GPT-4:", re.findall(GPT4, s))

enc = tiktoken.get_encoding("cl100k_base")
print(enc.encode("<|endoftext|>", allowed_special="all"))   # 1 token đặc biệt
print(enc.encode("<|endoftext|>", disallowed_special=()))  # coi như chữ thường
try:
    enc.encode("<|endoftext|>")                           # mặc định: báo lỗi
except ValueError as e:
    print("ValueError:", str(e)[:58])
```

Kết quả (đã chạy):

```
GPT-2: ['Năm', ' 2026', ',', ' tôi', ' đã', ' học', ' 12345', ' từ', '!!!', ' I', "'", 'VE', '  ', ' done', ' it', '.']
GPT-4: ['Năm', ' ', '202', '6', ',', ' tôi', ' đã', ' học', ' ', '123', '45', ' từ', '!!!', ' I', "'VE", '  ', ' done', ' it', '.']
[100257]
[27, 91, 8862, 728, 428, 91, 29]
ValueError: Encountered text corresponding to disallowed special token
```

Cách đọc pattern GPT-4 theo từng nhánh (phân cách bằng `|`, thử từ trái sang phải):

- `'(?i:[sdmt]|ll|ve|re)`: đuôi viết tắt tiếng Anh `'s 't 'll 've 're`, không phân biệt hoa thường.
- `[^\r\n\p{L}\p{N}]?+\p{L}+`: một cụm chữ cái (`\p{L}` = mọi chữ cái Unicode, gồm ệ, đ), cho phép dính một ký tự không phải chữ/số đứng trước (thường là dấu cách).
- `\p{N}{1,3}`: 1–3 chữ số.
- `  ?[^\s\p{L}\p{N}]++[\r\n]* `: cụm dấu câu.
- `\s*[\r\n]`, `\s+(?!\S)`, `\s+`: xuống dòng và khoảng trắng.

**Ví dụ số 2 — vì sao regex cần NFC**: dấu rời của dạng NFD (U+0300–U+036F) thuộc loại `\p{M}` (ký hiệu Mn), không phải chữ cái `\p{L}`. Nhánh `\p{L}+` dừng ngay trước dấu, nên "Tiếng Việt" dạng NFD bị cắt giữa chữ. BPE chạy trong từng mẩu, nên không bao giờ gộp lại được cả âm tiết.

```python
import unicodedata
import regex as re          # module re chuẩn báo lỗi "bad escape \p"

GPT4 = r"""'(?i:[sdmt]|ll|ve|re)|[^\r\n\p{L}\p{N}]?+\p{L}+|\p{N}{1,3}| ?[^\s\p{L}\p{N}]++[\r\n]*|\s*[\r\n]|\s+(?!\S)|\s+"""

def show(chunk):
    # in dấu rời dạng <U+xxxx> cho dễ thấy; chữ thường in nguyên
    return "".join(f"<U+{ord(c):04X}>" if unicodedata.combining(c) else c for c in chunk)

s = "Tiếng Việt"
for form in ["NFC", "NFD"]:
    t = unicodedata.normalize(form, s)
    chunks = re.findall(GPT4, t)
    print(form, len(chunks), "khúc:", [show(c) for c in chunks])
    print("    loại Unicode của các ký tự trong 'ệ':",
          [unicodedata.category(c) for c in unicodedata.normalize(form, "ệ")])
```

Kết quả (đã chạy, Python 3.13, regex 2026.9.29):

```
NFC 2 khúc: ['Tiếng', ' Việt']
    loại Unicode của các ký tự trong 'ệ': ['Ll']
NFD 6 khúc: ['Tie', '<U+0302><U+0301>', 'ng', ' Vie', '<U+0323><U+0302>', 't']
    loại Unicode của các ký tự trong 'ệ': ['Ll', 'Mn', 'Mn']
```

Dạng NFD cho 6 khúc thay vì 2: cặp dấu rời rơi vào nhánh dấu câu, tách "Tie" khỏi "ng". Pattern GPT-2 cho cùng kết quả. Đây là lý do thứ hai để chuẩn hoá NFC trước regex (lý do thứ nhất ở mục 2).

**Liên hệ LLM**: dấu cách dính **đầu** từ (`  tôi `), nên "tôi" đầu câu và " tôi" giữa câu là hai token khác nhau. o200k\_base dùng pattern mới hơn, tách theo chữ hoa/thường và gộp dấu kết hợp (`\p{M}`) vào chữ.

### 7. Special token

**Vì sao cần**: model cần tín hiệu không phải văn bản: "hết tài liệu", "bắt đầu lượt của người dùng", "điền vào chỗ trống". Special token là id dành riêng, không sinh ra từ BPE.

**Trực giác**: giống dấu "HẾT" trong điện tín: một ký hiệu riêng, không ai nhầm với chữ H, Ê, T ghép lại.

**Ví dụ số**: trong cl100k\_base, `<|endoftext|>` là một id duy nhất 100257. Nếu coi nó là chữ thường, nó thành 7 token `<`, `|`, `endo`… (`[27, 91, 8862, 728, 428, 91, 29]`). Mặc định tiktoken **báo lỗi** khi chuỗi người dùng chứa special token: nếu âm thầm chấp nhận, người dùng có thể chèn "hết tài liệu" giả vào prompt.

| Tokenizer | Special token | Id |
| --- | --- | --- |
| GPT-2 | `<\|endoftext\|>` | 50256 |
| cl100k\_base | `<\|endoftext\|>`, `<\|fim_prefix\|>`, `<\|fim_middle\|>`, `<\|fim_suffix\|>`, `<\|endofprompt\|>` | 100257–100260, 100276 |
| o200k\_base | `<\|endoftext\|>`, `<\|endofprompt\|>` | 199999, 200018 |

Trong tokenizer của mình, special token được xử lý **trước** regex: cắt chuỗi quanh special token bằng `re.split`, phần special tra thẳng id, phần còn lại đi qua `encode_ordinary`.

**Liên hệ LLM**: chat model thêm special token để đánh dấu vai (system/user/assistant). Mỗi special token mới cần thêm một hàng vào ma trận embedding và lớp output; bạn sẽ gặp lại khi fine-tune chat ở chặng 3.

### 8. Vocab size đánh đổi gì

**Vì sao cần**: `vocab_size` là siêu tham số duy nhất khi train BPE. Nó quyết định cùng lúc độ dài dãy và cỡ model.

**Trực giác**: từ điển viết tắt càng dày thì văn bản càng ngắn, nhưng bạn phải nhớ nhiều mục hơn, và mục hiếm dùng thì học kém.

**Ví dụ số tính tay**: model có embedding V × C tham số (và lớp output cùng cỡ nếu không dùng chung trọng số).

| Vocab V | C (độ rộng model) | Tham số embedding V × C |
| --- | --- | --- |
| 756 (Lab 4: 256 + 500) | 384 | 756 × 384 = 290.304 ≈ 0,29 M |
| 50.257 (GPT-2) | 768 | 50.257 × 768 = 38.597.376 ≈ 38,6 M |
| 200.019 (o200k\_base) | 384 | 200.019 × 384 ≈ 76,8 M |

Với GPT-2 small (124 M tham số), embedding chiếm khoảng 31%. Một model \~10 M tham số như Lab 5 mà dùng vocab o200k thì chỉ riêng bảng embedding đã gấp 7 lần cả model.

| Tăng vocab | Lợi | Hại |
| --- | --- | --- |
| Dãy ngắn hơn | Context chứa nhiều chữ hơn; attention rẻ hơn (tỷ lệ T²) | Embedding và softmax output lớn hơn |
| Token mang nhiều nghĩa hơn | Mỗi bước sinh ra nhiều chữ hơn | Token hiếm ít được train, embedding kém |

**Liên hệ LLM**: các thế hệ sau tăng vocab: GPT-2 50k → cl100k 100k → o200k 200k; Gemma 3 \~262k. Model lớn (hàng chục tỷ tham số) gánh được bảng embedding lớn. Model nhỏ của bạn ở Lab 5 nên dùng vocab vài nghìn.

### 9. Vì sao tiếng Việt tốn token hơn

**Vì sao cần**: API tính tiền và giới hạn context theo token. Cùng nội dung mà tốn gấp đôi token thì gấp đôi tiền, chậm gấp đôi, và context chứa được nửa văn bản.

**Trực giác**: có hai nguyên nhân cộng lại.

1. **Nhiều byte hơn**: chữ có dấu tốn 2–3 byte UTF-8 (mục 3).
2. **Ít merge hơn**: dữ liệu train tokenizer chủ yếu là tiếng Anh và code. BPE chọn cặp theo tần suất, nên phần lớn vocab dành cho tiếng Anh. Tiếng Việt ít được "viết tắt" nên bị cắt vụn.

**Ví dụ số** (đo thật, 5 cặp câu Việt–Anh cùng nghĩa; code ngay dưới):

| Tokenizer | Token VI | Token EN | VI / EN |
| --- | --- | --- | --- |
| GPT-2 (50k) | 274 | 72 | 3,81 |
| cl100k\_base (GPT-4, GPT-3.5) | 151 | 71 | 2,13 |
| o200k\_base (GPT-4o trở đi) | 95 | 71 | 1,34 |

```python
import tiktoken

pairs = [
    ("Hà Nội là thủ đô của Việt Nam, nằm bên bờ sông Hồng.",
     "Hanoi is the capital of Vietnam, located on the bank of the Red River."),
    ("Mô hình ngôn ngữ dự đoán từ tiếp theo dựa trên các từ đứng trước.",
     "A language model predicts the next word based on the preceding words."),
    ("Hôm nay trời mưa to nên tôi ở nhà đọc sách và uống trà.",
     "It is raining heavily today, so I stay home reading books and drinking tea."),
    ("Giá xăng tăng khiến chi phí vận chuyển hàng hoá cũng tăng theo.",
     "Rising fuel prices make the cost of transporting goods increase as well."),
    ("Học sinh cần ngủ đủ giấc để có sức khoẻ tốt và học tập hiệu quả.",
     "Students need enough sleep to stay healthy and study effectively."),
]
for name in ["gpt2", "cl100k_base", "o200k_base"]:
    enc = tiktoken.get_encoding(name)
    vi = sum(len(enc.encode(v)) for v, e in pairs)
    en = sum(len(enc.encode(e)) for v, e in pairs)
    print(f"{name:12s} VI={vi:4d}  EN={en:3d}  VI/EN={vi / en:.2f}")

enc = tiktoken.get_encoding("o200k_base")
for t in ["Việt Nam", "Tôi yêu Việt Nam."]:
    print(t, "->", [enc.decode_single_token_bytes(i).decode("utf-8", "replace") for i in enc.encode(t)])
```

Kết quả (đã chạy):

```
gpt2         VI= 274  EN= 72  VI/EN=3.81
cl100k_base  VI= 151  EN= 71  VI/EN=2.13
o200k_base   VI=  95  EN= 71  VI/EN=1.34
Việt Nam -> ['Vi', 'ệt', ' Nam']
Tôi yêu Việt Nam. -> ['T', 'ôi', ' yêu', ' Việt', ' Nam', '.']
```

Để ý: "Việt" đầu câu tốn 2 token, nhưng " Việt" (có dấu cách đứng trước) chỉ 1 token, vì dạng giữa câu phổ biến hơn trong dữ liệu train.

**Tính hệ quả chi phí** (giá giả định P đô la cho 1 triệu token input):

```latex
\text{Chi phí}_{VI} = \text{Chi phí}_{EN} \times \frac{\text{token}_{VI}}{\text{token}_{EN}}
```

Một tài liệu tiếng Anh 1 triệu token tốn P. Bản dịch tiếng Việt tốn khoảng 2,13 × P qua tokenizer kiểu cl100k và 1,34 × P qua o200k. Context 128k token chứa được khoảng 128 / 1,34 ≈ 95k "token-tiếng-Anh-tương-đương" nội dung tiếng Việt. Tỉ lệ đo trên 5 câu ngắn; Lab 4 bảng 10 đoạn sẽ cho con số chắc hơn.

**Liên hệ LLM**: OpenAI tăng vocab từ cl100k lên o200k và cải thiện rõ cho ngôn ngữ ngoài tiếng Anh. Tokenizer tự train trên tiếng Việt còn hiệu quả hơn nữa trên tiếng Việt: tokenizer 756 mục (Lab 4) đạt 2,96 byte/token trên chính tệp nó được train, cao hơn cl100k\_base (2,62) dù vocab nhỏ hơn 130 lần. o200k\_base đạt 4,18.

### Hiểu lầm thường gặp

- **"Một token = một từ."** Sai. Token có thể là nửa ký tự (byte E1 BB), một âm tiết, hay `  có thể ` (2 âm tiết + dấu cách).
- **"Khi encode, BPE gộp cặp xuất hiện nhiều nhất trong câu."** Sai. Số đếm chỉ dùng khi train. Khi encode, BPE gộp theo thứ tự merge đã học (id nhỏ nhất trước).
- **"`len(text)` bằng số byte."** Sai với tiếng Việt. `len("Việt")` = 4 (NFC) hoặc 6 (NFD), còn `len("Việt".encode())` = 6 hoặc 8.
- **"Vocab càng lớn càng tốt."** Không. Vocab lớn làm embedding phình to và token hiếm học kém; model nhỏ cần vocab nhỏ.

## Bài giảng 2 — Trực giác attention

Attention là phép tính cho phép mỗi token lấy thông tin từ các token khác, với mức độ tuỳ nội dung. Buổi 1 đọc phần này song song với 3Blue1Brown chương 5–6. Tuần 10 bạn sẽ code đúng những công thức dưới đây vào GPT.

### 1. Bức tranh tổng: một GPT gồm những gì

**Vì sao cần**: trước khi soi attention, cần biết nó nằm ở đâu trong model. Đây cũng là sơ đồ bạn vẽ tay ở buổi 1.

**Trực giác**: mỗi token là một vector C chiều chạy qua N khối giống nhau. Trong mỗi khối, **attention** cho các token "nói chuyện" với nhau, còn **MLP** cho từng token "tự suy nghĩ" riêng. Shape (B, T, C) giữ nguyên từ đầu đến cuối, chỉ đổi ở đầu vào (id) và đầu ra (logits).

```mermaid
flowchart TB
    A["id token (B, T)"] --> B["Embedding token + vị trí: (B, T, C)"]
    B --> C["LayerNorm"]
    C --> D["Multi-head attention có mask: (B, T, C)"]
    D --> E["Cộng residual: (B, T, C)"]
    B --> E
    E --> F["LayerNorm"]
    F --> G["MLP: C -> 4C -> C"]
    G --> H["Cộng residual: (B, T, C)"]
    E --> H
    H --> I["Lặp N khối, rồi LayerNorm"]
    I --> J["Linear ra logits: (B, T, V)"]
```

Ký hiệu dùng suốt bài: **B** = số chuỗi trong batch, **T** = số token mỗi chuỗi (độ dài context), **C** = số chiều mỗi vector token, **V** = cỡ vocab (Bài giảng 1).

**Liên hệ LLM**: GPT-3 có 96 khối, mỗi khối 96 head (theo 3Blue1Brown chương 6). Các model thương mại hiện hành (Claude, Gemini, GPT-5.x) không công bố số khối, số head hay C; khung decoder-only này là mẫu chung đã công bố của họ GPT và các model mở như Llama, Gemma.

### 2. Vấn đề: mỗi token cần thông tin từ token khác

**Vì sao cần**: ở Lab 3, MLP nhìn cố định 3 ký tự trước. Nhưng nghĩa của một từ phụ thuộc ngữ cảnh ở xa tuỳ ý: "bàn" trong "bàn thắng phút 90" khác "bàn" trong "bàn gỗ lát". Embedding ban đầu của "bàn" là như nhau trong cả hai câu.

**Trực giác**: cách thô nhất để "trộn ngữ cảnh" là lấy **trung bình** vector của mọi token đứng trước và chính nó. Chỉ lấy token đứng trước, vì khi sinh văn bản tương lai chưa có.

**Ví dụ số tính tay 1 — trung bình nhân quả**: 3 token, mỗi token 2 chiều: x₁ = (1, 2), x₂ = (3, 4), x₃ = (5, 6).

- Token 1 chỉ thấy chính nó: (1, 2).
- Token 2 thấy x₁, x₂: ((1+3)/2, (2+4)/2) = (2, 3).
- Token 3 thấy cả ba: ((1+3+5)/3, (2+4+6)/3) = (3, 4).

Viết dạng ma trận: ma trận trọng số W tam giác dưới, mỗi hàng cộng bằng 1, rồi out = W × x.

```latex
W = \begin{pmatrix} 1 & 0 & 0 \\ \tfrac{1}{2} & \tfrac{1}{2} & 0 \\ \tfrac{1}{3} & \tfrac{1}{3} & \tfrac{1}{3} \end{pmatrix}, \qquad \text{out}_t = \sum_{s \le t} W_{ts}\, x_s
```

```python
import numpy as np

x = np.array([[1., 2.],      # token 1
              [3., 4.],      # token 2
              [5., 6.]])     # token 3
W = np.tril(np.ones((3, 3)))             # tam giác dưới: token t chỉ thấy token 1..t
W = W / W.sum(axis=1, keepdims=True)     # chuẩn hoá mỗi hàng để tổng = 1
print(W.round(4))
print(W @ x)                             # mỗi hàng = trung bình các token đến nó
```

Kết quả (đã chạy):

```
[[1.     0.     0.    ]
 [0.5    0.5    0.    ]
 [0.3333 0.3333 0.3333]]
[[1. 2.]
 [2. 3.]
 [3. 4.]]
```

Vấn đề còn lại: trọng số đều nhau là quá ngây thơ. "ngủ" trong "con mèo đen ngủ" cần nhìn "mèo" nhiều hơn "đen". **Attention = trung bình có trọng số, với trọng số tính từ nội dung các token.**

**Liên hệ LLM**: Karpathy dùng đúng mẹo `tril` này trong video "Let's build GPT" (tuần 10) trước khi giới thiệu self-attention.

### 3. Q, K, V: câu hỏi, nhãn, nội dung

**Vì sao cần**: để trọng số phụ thuộc nội dung, mỗi token cần nói "tôi đang tìm gì", "tôi có gì", và "nếu bạn chọn tôi, tôi đưa bạn cái gì". Ba vai này là ba phép chiếu tuyến tính học được.

**Trực giác — thư viện**:

| Vector | Tính bằng | Vai | Ví dụ với "con mèo đen ngủ" |
| --- | --- | --- | --- |
| Query q = x · W\_Q | Mỗi token | **Câu hỏi**: tôi cần loại thông tin nào? | "ngủ" hỏi: ai là chủ thể của tôi? |
| Key k = x · W\_K | Mỗi token | **Nhãn gáy sách**: tôi chứa loại thông tin gì? | "mèo" dán nhãn: danh từ chỉ con vật |
| Value v = x · W\_V | Mỗi token | **Nội dung sách**: được chọn thì tôi đưa gì? | "mèo" đưa ra: thông tin "mèo, số ít, động vật" |

Mỗi token so câu hỏi của mình với nhãn của mọi token (tích vô hướng q · k). Khớp càng nhiều thì điểm càng cao. Softmax biến điểm thành trọng số cộng bằng 1, rồi lấy trung bình có trọng số của các **value**. Tách key và value vì "cách để người khác tìm thấy tôi" khác "thông tin tôi muốn chuyển đi".

**Tích vô hướng đo gì**: q · k = |q| × |k| × cos(góc). Hai vector cùng hướng cho số dương lớn, vuông góc cho 0, ngược hướng cho số âm. Ví dụ: (2, 2) · (2, 0) = 4; (1, 0) · (0, 1) = 0.

Công thức đầy đủ của một head (scaled dot-product attention, bài báo "Attention Is All You Need"):

```latex
\mathrm{Attention}(Q, K, V) = \mathrm{softmax}\!\left(\frac{Q K^{\top}}{\sqrt{d_k}} + M\right) V, \qquad M_{ts} = \begin{cases} 0 & s \le t \\ -\infty & s > t \end{cases}
```

Trong đó Q, K, V có shape (T, d\_k), M là mask nhân quả, softmax lấy theo từng hàng.

**Liên hệ LLM**: W\_Q, W\_K, W\_V là tham số học được; chúng chiếm phần lớn tham số phần attention trong mọi LLM. "Câu hỏi" hay "nhãn" chỉ là cách diễn giải; model tự học nên hỏi gì qua gradient.

### 4. Ví dụ số đầy đủ: 3 token, d = 2

**Vì sao cần**: tính tay một lần trọn vẹn thì bạn sẽ không bao giờ nhầm thứ tự các bước trong code.

**Đề**: 3 token với vector X và ba ma trận chiếu:

```latex
X = \begin{pmatrix} 1 & 0 \\ 0 & 2 \\ 1 & 1 \end{pmatrix},\quad W_Q = \begin{pmatrix} 1 & 0 \\ 1 & 1 \end{pmatrix},\quad W_K = \begin{pmatrix} 0 & 1 \\ 1 & 0 \end{pmatrix},\quad W_V = \begin{pmatrix} 1 & 0 \\ 0 & 1 \end{pmatrix}
```

**Bước 1 — chiếu ra Q, K, V** (mỗi hàng của X nhân ma trận):

- Q = X × W\_Q: hàng 1 = (1·1 + 0·1, 1·0 + 0·1) = (1, 0); hàng 2 = (0 + 2, 0 + 2) = (2, 2); hàng 3 = (1 + 1, 0 + 1) = (2, 1).
- K = X × W\_K (W\_K đổi chỗ hai cột): (0, 1), (2, 0), (1, 1).
- V = X × W\_V = X: (1, 0), (0, 2), (1, 1).

**Bước 2 — điểm QKᵀ** (hàng t, cột s = q\_t · k\_s):

|  | k₁ = (0, 1) | k₂ = (2, 0) | k₃ = (1, 1) |
| --- | --- | --- | --- |
| q₁ = (1, 0) | 0 | 2 | 1 |
| q₂ = (2, 2) | 2 | 4 | 4 |
| q₃ = (2, 1) | 1 | 4 | 3 |

**Bước 3 — chia √d = √2 ≈ 1,4142**: hàng 1 = (0; 1,4142; 0,7071); hàng 2 = (1,4142; 2,8284; 2,8284); hàng 3 = (0,7071; 2,8284; 2,1213).

**Bước 4 — mask nhân quả**: ô (t, s) với s > t thành −∞ (token không được nhìn tương lai). Hàng 1 = (0; −∞; −∞); hàng 2 = (1,4142; 2,8284; −∞); hàng 3 giữ nguyên.

**Bước 5 — softmax từng hàng** (trừ giá trị lớn nhất trước cho dễ tính; e^(−∞) = 0):

- Hàng 1: chỉ một ô hữu hạn → (1; 0; 0).
- Hàng 2: trừ 2,8284 → (−1,4142; 0). e^(−1,4142) = 0,2431; e⁰ = 1; tổng 1,2431. Trọng số = (0,1956; 0,8044; 0).
- Hàng 3: trừ 2,8284 → (−2,1213; 0; −0,7071). Mũ: 0,1199; 1; 0,4931; tổng 1,6130. Trọng số = (0,0743; 0,6200; 0,3057).

**Bước 6 — nhân V**:

- out₁ = 1 × (1, 0) = **(1, 0)**.
- out₂ = 0,1956 × (1, 0) + 0,8044 × (0, 2) = **(0,1956; 1,6089)**.
- out₃ = 0,0743 × (1, 0) + 0,6200 × (0, 2) + 0,3057 × (1, 1) = (0,0743 + 0,3057; 1,2400 + 0,3057) = **(0,3800; 1,5457)**.

Đọc kết quả: token 3 dành 62% sự chú ý cho token 2, vì q₃ = (2, 1) cùng hướng nhất với k₂ = (2, 0).

Kiểm bằng PyTorch (chạy trên Mac hoặc PC, CPU là đủ):

```python
import torch
import torch.nn.functional as F

X  = torch.tensor([[1., 0.], [0., 2.], [1., 1.]])
Wq = torch.tensor([[1., 0.], [1., 1.]])
Wk = torch.tensor([[0., 1.], [1., 0.]])
Wv = torch.eye(2)

Q, K, V = X @ Wq, X @ Wk, X @ Wv
d = Q.shape[-1]
S = Q @ K.T / d**0.5                                    # bước 2-3: điểm, chia √d
mask = torch.tril(torch.ones(3, 3, dtype=torch.bool))   # True = được nhìn
S = S.masked_fill(~mask, float("-inf"))                 # bước 4: che tương lai
A = F.softmax(S, dim=-1)                                # bước 5: softmax theo hàng
out = A @ V                                             # bước 6: trung bình có trọng số của V
print(A)
print(out)

# So với hàm dựng sẵn của PyTorch (cùng công thức, scale mặc định 1/√d)
ref = F.scaled_dot_product_attention(Q[None], K[None], V[None], is_causal=True)[0]
print(torch.allclose(out, ref, atol=1e-6))
```

Kết quả kỳ vọng:

```
tensor([[1.0000, 0.0000, 0.0000],
        [0.1956, 0.8044, 0.0000],
        [0.0743, 0.6200, 0.3057]])
tensor([[1.0000, 0.0000],
        [0.1956, 1.6089],
        [0.3800, 1.5457]])
True
```

**Liên hệ LLM**: `F.scaled_dot_product_attention` là hàm PyTorch gọi FlashAttention trên GPU. Lab 5 bạn viết tay trước, rồi thay bằng hàm này để nhanh hơn trên RTX 5060.

### 5. Mask nhân quả

**Vì sao cần**: GPT được train để đoán token kế tiếp. Nếu token t thấy token t+1, nó "chép bài" và loss về gần 0 mà không học gì.

**Trực giác**: mask cho phép train T bài toán "đoán tiếp" cùng lúc trên một chuỗi: vị trí 1 đoán token 2, vị trí 2 đoán token 3…, mỗi vị trí chỉ thấy quá khứ của nó. Đặt −∞ **trước** softmax để trọng số ra đúng 0 mà các trọng số còn lại vẫn cộng bằng 1.

**Ví dụ số**: ở mục 4, nếu đặt 0 **sau** softmax thay vì −∞ trước, hàng 1 không mask có softmax (0; 1,4142; 0,7071) = (0,1400; 0,5760; 0,2840)… xóa hai ô sau còn 0,1400, tổng không còn bằng 1. Mask đúng cho hàng 1 là (1; 0; 0).

**Liên hệ LLM**: mọi LLM sinh văn bản (decoder-only) đều dùng mask này. Nhờ nó, khi sinh từng token, kết quả K, V của token cũ không đổi và có thể lưu lại: đó là **KV cache** bạn học ở chặng 3.

### 6. Vì sao chia √d

**Vì sao cần**: không chia thì với d lớn, điểm q · k rất lớn, softmax gần như dồn hết vào một token (giống one-hot). Gradient qua softmax bão hoà gần 0, model học chậm, giống tanh bão hoà ở tuần 8.

**Trực giác**: q · k là tổng của d số hạng ngẫu nhiên. Cộng càng nhiều số hạng thì tổng càng dao động mạnh. Chia cho √d kéo độ dao động về cỡ 1, bất kể d.

**Công thức**: nếu mọi q\_i, k\_i độc lập, trung bình 0, phương sai 1 thì mỗi tích q\_i k\_i có phương sai 1, và phương sai của tổng là tổng phương sai:

```latex
\mathrm{Var}(q \cdot k) = \sum_{i=1}^{d} \mathrm{Var}(q_i k_i) = d, \qquad \mathrm{Var}\!\left(\frac{q \cdot k}{\sqrt{d}}\right) = \frac{d}{d} = 1
```

**Ví dụ số tính tay 2 — softmax bão hoà**: với điểm z = (1, 2, 3), softmax = e^z / tổng = (2,718; 7,389; 20,09) / 30,19 = (0,090; 0,245; 0,665). Nhân điểm lên 8 (độ lệch chuẩn √64 = 8 khi d = 64 mà quên chia): z = (8, 16, 24). Trừ 24: (−16, −8, 0). e^(−8) ≈ 0,000335 và e^(−16) ≈ 0,0000001. Trọng số ≈ (0,0000; 0,0003; 0,9997), gần one-hot.

```python
import numpy as np

rng = np.random.default_rng(0)
for d in [2, 16, 64, 512]:
    q = rng.standard_normal((10000, d))   # 10.000 vector q, mỗi phần tử ~ N(0, 1)
    k = rng.standard_normal((10000, d))
    s = (q * k).sum(axis=1)               # 10.000 tích vô hướng q·k
    print(f"d={d:3d}  var(q·k)={s.var():7.2f}   var(q·k/√d)={(s / np.sqrt(d)).var():.3f}")

def softmax(z):
    e = np.exp(z - z.max())
    return e / e.sum()

np.set_printoptions(precision=4, suppress=True)
z = np.array([1.0, 2.0, 3.0])
print("softmax(z)   =", softmax(z))
print("softmax(8*z) =", softmax(8 * z))   # điểm lớn gấp 8 lần (như khi d=64 mà không chia)
```

Kết quả (đã chạy, seed 0):

```
d=  2  var(q·k)=   2.03   var(q·k/√d)=1.013
d= 16  var(q·k)=  16.06   var(q·k/√d)=1.004
d= 64  var(q·k)=  64.36   var(q·k/√d)=1.006
d=512  var(q·k)= 510.72   var(q·k/√d)=0.997
softmax(z)   = [0.09   0.2447 0.6652]
softmax(8*z) = [0.     0.0003 0.9997]
```

**Liên hệ LLM**: d ở đây là số chiều **mỗi head** (head\_size), không phải C. GPT-2 small có C = 768, 12 head nên chia √64 = 8. Một số model mở mới thêm LayerNorm/RMSNorm cho q và k ("QK-norm") để điểm càng ổn định; cùng một mục đích với việc chia √d.

### 7. Multi-head và shape từng bước

**Vì sao cần**: một token cần hỏi nhiều câu khác nhau cùng lúc: "chủ thể của tôi là ai", "từ liền trước là gì", "câu này đang nói về chủ đề nào". Một softmax chỉ cho một phân bố trọng số, nên một head chỉ trả lời tốt một loại câu hỏi.

**Trực giác**: chia C chiều thành n\_head nhóm, mỗi nhóm head\_size = C / n\_head chiều. Mỗi head chạy attention độc lập trên nhóm của mình, rồi nối kết quả lại và trộn bằng một ma trận W\_O. Tổng chi phí tính toán gần bằng một head rộng C.

**Ví dụ số — shape với B = 4, T = 6, C = 32, n\_head = 4, head\_size = 8**:

| Bước | Phép tính | Shape |
| --- | --- | --- |
| 1 | Đầu vào x | (4, 6, 32) = (B, T, C) |
| 2 | `qkv = x @ W_qkv` (W\_qkv: 32 × 96) | (4, 6, 96) |
| 3 | Tách thành q, k, v | mỗi cái (4, 6, 32) |
| 4 | `view(B, T, nh, hs)` | (4, 6, 4, 8) |
| 5 | `transpose(1, 2)`: đưa head ra trước | (4, 4, 6, 8) = (B, nh, T, hs) |
| 6 | `q @ k.transpose(-2, -1) / √8` | (4, 4, 6, 6) = (B, nh, T, T) |
| 7 | Mask + softmax theo chiều cuối | (4, 4, 6, 6) |
| 8 | `att @ v` | (4, 4, 6, 8) |
| 9 | `transpose(1, 2).view(B, T, C)`: nối các head | (4, 6, 32) |
| 10 | `y @ W_O` (32 × 32) | (4, 6, 32) |

Ma trận attention có shape (T, T) cho mỗi head và mỗi chuỗi: bộ nhớ tăng theo T². T = 6 còn nhỏ; T = 128.000 thì mỗi ma trận có 1,6 × 10¹⁰ ô, vì vậy cần FlashAttention.

```python
import torch
import torch.nn as nn
import torch.nn.functional as F

class CausalSelfAttention(nn.Module):
    def __init__(self, C, n_head):
        super().__init__()
        assert C % n_head == 0
        self.n_head = n_head
        self.qkv = nn.Linear(C, 3 * C, bias=False)    # tạo Q, K, V cùng lúc
        self.proj = nn.Linear(C, C, bias=False)       # W_O: trộn các head

    def forward(self, x):
        B, T, C = x.shape
        hs = C // self.n_head
        q, k, v = self.qkv(x).split(C, dim=2)                # mỗi cái (B, T, C)
        q = q.view(B, T, self.n_head, hs).transpose(1, 2)    # (B, nh, T, hs)
        k = k.view(B, T, self.n_head, hs).transpose(1, 2)
        v = v.view(B, T, self.n_head, hs).transpose(1, 2)
        att = (q @ k.transpose(-2, -1)) / hs**0.5            # (B, nh, T, T)
        mask = torch.tril(torch.ones(T, T, dtype=torch.bool, device=x.device))
        att = att.masked_fill(~mask, float("-inf"))
        att = F.softmax(att, dim=-1)
        y = att @ v                                          # (B, nh, T, hs)
        y = y.transpose(1, 2).contiguous().view(B, T, C)     # (B, T, C)
        return self.proj(y), att

torch.manual_seed(0)
m = CausalSelfAttention(C=32, n_head=4)
x = torch.randn(4, 6, 32)
with torch.no_grad():
    y, att = m(x)
    print(y.shape, att.shape)
    print(torch.allclose(att.sum(dim=-1), torch.ones(4, 4, 6)))  # mỗi hàng cộng = 1
    print(att[0, 0, 0])                                          # token đầu chỉ nhìn chính nó
```

Kết quả kỳ vọng:

```
torch.Size([4, 6, 32]) torch.Size([4, 4, 6, 6])
True
tensor([1., 0., 0., 0., 0., 0.])
```

**Liên hệ LLM**: các LLM mở hiện nay (Llama, Gemma, Qwen) dùng biến thể GQA: nhiều head query dùng chung một cặp K, V để KV cache nhỏ hơn. Thiết kế attention cụ thể của Claude, Gemini, GPT-5.x không được công bố.

### 8. Viết Q, K, V bằng lời (sản phẩm buổi 1)

Trang viết tay của bạn đạt khi trả lời đủ 5 ý sau, mỗi ý 1–2 câu:

1. Q, K, V đều tính từ **cùng** vector x của token qua ba ma trận học được khác nhau.
2. q\_t · k\_s đo mức "khớp" giữa câu hỏi của token t và nhãn của token s.
3. Softmax theo hàng biến điểm thành trọng số không âm, cộng bằng 1.
4. Đầu ra của token t là trung bình có trọng số các value v\_s với s ≤ t.
5. Chia √d giữ phương sai điểm quanh 1; mask −∞ cấm nhìn tương lai.

### Hiểu lầm thường gặp

- **"Attention làm thay đổi trọng số của model."** Sai. Trọng số attention (ma trận T × T) tính lại cho mỗi câu, không phải tham số. Tham số chỉ là W\_Q, W\_K, W\_V, W\_O.
- **"Chia cho √C."** Sai. Chia cho √(head\_size). Với C = 32, 4 head thì chia √8, không phải √32.
- **"Mask bằng cách nhân 0 sau softmax."** Sai. Phải đặt −∞ trước softmax, nếu không tổng mỗi hàng không còn bằng 1 (mục 5).
- **"Softmax theo cột cũng được."** Sai. Mỗi hàng t là phân bố chú ý của token t, nên softmax theo chiều cuối (`dim=-1`).

## Lab 4 — Tokenizer BPE tự viết cho tiếng Việt

Lab viết lại tokenizer BPE cấp byte theo [minbpe](https://github.com/karpathy/minbpe): `get_stats`, `merge`, `train`, `encode`, `decode`, regex tách kiểu GPT-4, special token, `save`/`load`. Sau đó (1) train 500 lượt gộp trên khoảng 1 MB tiếng Việt, (2) kiểm `decode(encode(x)) == x` trên 1.000 câu, (3) so số token 10 cặp câu Việt–Anh với `tiktoken`. Mục tiêu số: 1.000/1.000 câu khứ hồi đúng, và tokenizer 756 mục tốn ít token tiếng Việt hơn tiếng Anh.

Chỉ cần Python 3.10 trở lên, gói `regex` và `tiktoken`. Không cần GPU: train 500 lượt gộp mất dưới 1 giây trên CPU khi soạn bài. File `models/vi500.model` của lab này sẽ được dùng lại ở Lab 5.

**Về các con số trong lab.** Mọi số là số thật, chạy trên Python 3.13 khi soạn bài. Môi trường soạn bài không có mạng, nên có hai giới hạn. Thứ nhất, không tải được Wikipedia: dữ liệu khi soạn là **văn bản mẫu tự sinh** từ các mẫu câu trong `gom_van_ban.py`, không phải văn bản thật. Thứ hai, không cài được `tiktoken`: hai cột cl100k\_base và o200k\_base ở Bước 4 được đo bằng file mã hoá gốc của OpenAI, cách làm ghi ở Bước 4. Khi bạn dùng văn bản thật, số của bạn sẽ khác; bảng ở mỗi bước nói rõ khác theo hướng nào.

Cách học: đọc Bài giảng 1 mục 4–7 trước. Mỗi bước, gõ lại code thay vì chép, chạy, so với "Kết quả kỳ vọng", rồi làm "Tự kiểm tra".

### Cấu trúc thư mục

```
ai-roadmap/week09/
├── nguon/            # bước 0 — văn bản tiếng Việt thật bạn tự gom (không đưa lên git)
├── lay_wiki.py       # bước 0 — tuỳ chọn: lấy bài Wikipedia vào nguon/
├── gom_van_ban.py    # bước 0 — tạo du_lieu/vi.txt và du_lieu/cau_test.txt
├── du_lieu/
│   ├── vi.txt        # khoảng 1 MB để train
│   └── cau_test.txt  # 1.000 câu lấy từ phần sau 1 MB
├── bpe.py            # bước 1 — get_stats, merge, lớp Tokenizer (train, encode, decode, save, load)
├── train.py          # bước 2 — 500 lượt gộp, lưu models/
├── models/
│   ├── vi500.model   # merges + regex + special token, đủ để load lại
│   ├── vi500.vocab   # bản cho người đọc, không dùng để load
│   └── lab5.model    # bước 5 — tokenizer vocab lớn cho Lab 5
├── test_roundtrip.py # bước 3 — khứ hồi 1.000 câu và các ca khó
├── so_sanh.py        # bước 4 — 10 cặp Việt–Anh × 3 tokenizer
├── so_sanh.md        # bảng sinh ra ở bước 4
├── tok_lab4.py       # bước 5 — lớp Lab4Tok, train lại vocab lớn cho Lab 5
└── README.md         # bước 5
```

### Bước 0 — Môi trường và dữ liệu

Mục tiêu: có `du_lieu/vi.txt` khoảng 1.000.000 byte, chuẩn NFC, và `du_lieu/cau_test.txt` đúng 1.000 câu lấy từ phần văn bản không dùng để train.

```bash
mkdir -p ai-roadmap/week09 && cd ai-roadmap/week09
python3 -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install regex tiktoken
python -c "import regex, tiktoken; tiktoken.get_encoding('cl100k_base'); print('ok')"
```

Kết quả kỳ vọng: `ok`. Lần đầu `get_encoding` tải file BPE từ máy chủ của OpenAI, nên cần mạng; các lần sau dùng bản đã lưu trên máy. Trên Python hệ thống của Linux mới, `pip` có thể báo `externally-managed-environment`; dùng venv như trên, hoặc thêm `--break-system-packages`. Nếu dòng kiểm tra lỗi, cứ làm tiếp: Bước 4 tự xử lý trường hợp thiếu `tiktoken`.

**Dữ liệu.** Cần ít nhất 1,2 MB văn bản tiếng Việt: 1 MB để train, phần dư để lấy 1.000 câu test. Có ba cách, theo thứ tự nên làm:

1. **Wikipedia tiếng Việt** qua thư viện `datasets` (`pip install datasets`), lấy dần từng bài cho tới khi đủ. Script dưới đây chưa chạy được khi soạn bài vì không có mạng.
2. **Tự gom**: chép bài báo, truyện, sách giáo khoa bạn có quyền dùng vào các tệp văn bản UTF-8 trong `nguon/`. Văn bản nhiều chủ đề thì tokenizer học tốt hơn.
3. **Dự phòng**: để `nguon/` trống. `gom_van_ban.py` tự sinh văn bản mẫu từ 172 cụm từ và câu mẫu, đủ để chạy hết lab. Đây là cách đã dùng khi soạn bài.

```python
# lay_wiki.py — tuỳ chọn: lấy khoảng 1,3 MB bài Wikipedia tiếng Việt vào nguon/
import os
from datasets import load_dataset

os.makedirs("nguon", exist_ok=True)
ds = load_dataset("wikimedia/wikipedia", "20231101.vi", split="train", streaming=True)
tong = 0
with open("nguon/wiki_vi.txt", "w", encoding="utf-8") as f:
    for bai in ds:                        # streaming: không tải cả bộ vài GB về máy
        f.write(bai["text"] + "\n\n")
        tong += len(bai["text"].encode("utf-8"))
        if tong > 1_300_000:
            break
print("đã ghi", tong, "byte")
```

Script chính đọc mọi tệp trong `nguon/`, đổi về NFC (mục 2 Bài giảng 1), cắt đúng 1 MB đầu làm `vi.txt`. Câu test lấy từ phần **sau** 1 MB, tức là từ đoạn văn tokenizer không được train trên đó.

```python
# gom_van_ban.py — bước 0: tạo du_lieu/vi.txt (khoảng 1 MB) và du_lieu/cau_test.txt (1.000 câu)
# Cách 1 (nên làm): bỏ các tệp văn bản tiếng Việt thật (tổng từ 1,2 MB trở lên) vào nguon/ rồi chạy.
# Cách 2 (dự phòng): nguon/ trống thì script tự sinh văn bản mẫu từ các mẫu câu bên dưới.
import glob
import os
import random
import re
import unicodedata

MUC_TIEU = 1_000_000          # số byte UTF-8 cho tệp train
SO_CAU_TEST = 1000

def lam_sach(s):
    s = unicodedata.normalize("NFC", s)          # mọi chữ có dấu về dạng dựng sẵn
    s = re.sub(r"<[^>]+>", " ", s)               # bỏ thẻ <doc ...> của WikiExtractor
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()

def tach_cau(s):
    cau = [" ".join(c.split()) for c in re.split(r"(?<=[.!?])\s+", s)]   # gộp xuống dòng trong câu
    return [c for c in cau if len(c) > 20]

# ---------- văn bản mẫu tự soạn (chỉ dùng khi không có nguồn thật) ----------
CHU_NGU = ["Tôi", "Chúng tôi", "Bạn Lan", "Anh Minh", "Chị Hoa", "Bà ngoại", "Ông Tư", "Cô giáo",
           "Thầy hiệu trưởng", "Người nông dân", "Các em học sinh", "Nhóm kỹ sư", "Bác sĩ Hùng",
           "Công ty", "Thành phố", "Chính quyền xã", "Gia đình tôi", "Mẹ tôi", "Bố tôi", "Người dân",
           "Đội bóng", "Hợp tác xã", "Sinh viên năm nhất", "Nhà khoa học", "Phóng viên", "Người bán hàng",
           "Cậu bé", "Cô gái", "Ban tổ chức", "Hội đồng", "Lớp chúng tôi", "Ngân hàng", "Bệnh viện tỉnh"]
DONG_TU = ["đã xây dựng", "đang tìm hiểu", "muốn mua", "vừa hoàn thành", "sẽ tổ chức", "thường ghé thăm",
           "rất thích", "không quên", "cần sửa lại", "đã giới thiệu", "đang chuẩn bị", "quyết định bán",
           "lần đầu nhìn thấy", "chăm sóc", "kiểm tra", "nghiên cứu", "trồng thêm", "viết về", "nói chuyện về",
           "học cách làm", "mang theo", "cải tạo", "phát hiện", "đóng góp cho", "đầu tư vào", "dọn dẹp",
           "chụp ảnh", "lên kế hoạch cho", "thảo luận về", "đánh giá lại"]
TAN_NGU = ["ngôi nhà mới", "cánh đồng lúa", "con đường làng", "chiếc xe đạp cũ", "bài toán khó",
           "cuốn sách lịch sử", "vườn rau sạch", "dự án điện mặt trời", "trường tiểu học", "khu chợ đêm",
           "chiếc cầu bắc qua sông", "món phở bò", "bức tranh sơn mài", "hệ thống tưới nước",
           "phần mềm quản lý", "lễ hội mùa xuân", "đàn gà", "bến xe khách", "thư viện của xã", "con thuyền",
           "nhà máy giấy", "quyển từ điển", "giống lúa mới", "bản đồ thành phố", "chiếc máy tính",
           "những cây cà phê", "khu rừng ngập mặn", "đội văn nghệ", "trạm y tế", "căn bếp nhỏ",
           "quán cà phê ven hồ", "tuyến xe buýt", "ngọn hải đăng", "vụ mùa năm nay", "kỳ thi tốt nghiệp"]
NOI_CHON = ["ở Hà Nội", "tại Đà Nẵng", "ở Huế", "tại Thành phố Hồ Chí Minh", "ở Cần Thơ", "tại Hải Phòng",
            "ở vùng núi phía Bắc", "ở đồng bằng sông Cửu Long", "tại Tây Nguyên", "ở ven biển miền Trung",
            "trong làng", "ngoài phố", "ở quê", "tại thị trấn", "bên bờ sông Hồng", "gần chợ Bến Thành",
            "ở Đà Lạt", "tại Quy Nhơn", "ở Nghệ An", "trên đảo Phú Quốc"]
TINH = ["Hà Nội", "Đà Nẵng", "Huế", "Cần Thơ", "Hải Phòng", "Nghệ An", "Lâm Đồng", "Bình Định",
        "Quảng Ninh", "An Giang", "Thanh Hoá", "Đắk Lắk"]
THOI_GIAN = ["Sáng nay", "Hôm qua", "Năm ngoái", "Tuần trước", "Cuối tháng này", "Mỗi buổi chiều",
             "Từ đầu năm", "Vào mùa mưa", "Sau Tết", "Trong kỳ nghỉ hè", "Tối thứ bảy", "Đầu năm học",
             "Mấy hôm nay", "Ngày mai", "Đêm qua"]
LY_DO = ["vì giá cả tăng nhanh", "để phục vụ người dân", "nhờ sự giúp đỡ của hàng xóm",
         "dù trời mưa rất to", "vì muốn tiết kiệm chi phí", "để chuẩn bị cho mùa khô",
         "theo đề nghị của nhà trường", "sau nhiều tháng chờ đợi", "nhờ vốn vay ưu đãi",
         "khi con cái đã lớn", "vì đường sá xuống cấp", "để kịp khai giảng"]
NHAN_XET = ["Mọi người đều rất vui.", "Kết quả tốt hơn mong đợi.", "Công việc vẫn còn nhiều khó khăn.",
            "Ai cũng thấy đó là một quyết định đúng.", "Nhiều người vẫn chưa hiểu lý do.",
            "Chi phí cao hơn dự kiến khoảng một phần ba.", "Báo địa phương đã đưa tin về việc này.",
            "Trẻ em trong xóm thích nhất là chỗ này.", "Đây là lần thứ hai việc như vậy xảy ra.",
            "Người già nói chưa từng thấy điều gì tương tự."]
DOAN_VIET_TAY = [   # cố ý KHÔNG trùng 10 cặp câu ở so_sanh.py, để bảng so sánh không bị "lộ đề"
    "Hồ Hoàn Kiếm nằm giữa phố cổ. Buổi sáng, người già ra tập dưỡng sinh, còn thanh niên chạy bộ quanh hồ.",
    "Máy tính chỉ hiểu con số. Muốn đưa chữ vào máy, ta phải đổi mỗi chữ thành một hay nhiều số nguyên.",
    "Tiếng Việt có sáu thanh: ngang, huyền, sắc, hỏi, ngã, nặng. Một chữ như \"người\" mang cả dấu móc lẫn dấu huyền.",
    "Mùa lũ năm ấy, nước dâng cao tới mái nhà. Cả xóm phải dọn lên trường học ở trên đồi suốt hai tuần.",
    "Chiếc xe máy cũ của ông đã chạy hơn ba mươi năm. Ông bảo chỉ cần thay dầu đều đặn là xe còn khoẻ.",
]

def thuong_dau(s):
    # đứng sau dấu phẩy thì viết thường chữ đầu; riêng "Tôi" giữ nguyên cho đơn giản
    return s if s.split()[0] in ("Tôi",) else s[0].lower() + s[1:]

def sinh_van_ban_mau(n_byte, seed):
    rng = random.Random(seed)
    doan, tong = [], 0
    while tong < n_byte:
        cau = []
        for _ in range(rng.randint(3, 6)):
            loai = rng.random()
            if loai < 0.55:
                c = f"{rng.choice(THOI_GIAN)}, {thuong_dau(rng.choice(CHU_NGU))} {rng.choice(DONG_TU)} {rng.choice(TAN_NGU)} {rng.choice(NOI_CHON)}."
                c = c[0].upper() + c[1:]
            elif loai < 0.8:
                c = f"{rng.choice(CHU_NGU)} {rng.choice(DONG_TU)} {rng.choice(TAN_NGU)} {rng.choice(LY_DO)}."
            elif loai < 0.9:
                c = (f"Năm {rng.randint(1990, 2026)}, {rng.choice(TINH)} có khoảng {rng.randint(2, 980)}.{rng.randint(0, 999):03d} "
                     f"học sinh, trong đó {rng.randint(30, 70)}% là nữ.")
            else:
                c = rng.choice(NHAN_XET)
            cau.append(c)
        if rng.random() < 0.05:
            cau.append(rng.choice(DOAN_VIET_TAY))
        p = " ".join(cau)
        doan.append(p)
        tong += len(p.encode("utf-8")) + 2
    return "\n\n".join(doan)

if __name__ == "__main__":
    os.makedirs("du_lieu", exist_ok=True)
    tep = sorted(f for f in glob.glob("nguon/**/*", recursive=True) if os.path.isfile(f))
    if tep:
        text = lam_sach("\n\n".join(open(f, encoding="utf-8", errors="replace").read() for f in tep))
        nguon = f"{len(tep)} tệp trong nguon/"
    else:
        print("CẢNH BÁO: nguon/ trống, dùng văn bản mẫu tự sinh (lặp mẫu câu, không phải văn bản thật).")
        text = lam_sach(sinh_van_ban_mau(MUC_TIEU + 300_000, seed=42))
        nguon = "văn bản mẫu tự sinh"
    b = text.encode("utf-8")
    train = b[:MUC_TIEU].decode("utf-8", errors="ignore")       # cắt đúng 1 MB, bỏ mảnh ký tự dở
    train = train[: train.rfind("\n")]                          # kết thúc ở cuối một đoạn
    phan_con_lai = b[MUC_TIEU:].decode("utf-8", errors="ignore")
    cau = tach_cau(phan_con_lai)
    assert len(cau) >= SO_CAU_TEST, f"chỉ có {len(cau)} câu ngoài phần train, cần thêm văn bản"
    cau = random.Random(0).sample(cau, SO_CAU_TEST)
    open("du_lieu/vi.txt", "w", encoding="utf-8").write(train)
    open("du_lieu/cau_test.txt", "w", encoding="utf-8").write("\n".join(cau) + "\n")
    print("nguồn:", nguon)
    print("vi.txt:", len(train.encode("utf-8")), "byte,", len(train), "ký tự")
    print("cau_test.txt:", len(cau), "câu (lấy từ phần KHÔNG dùng để train)")
    print("NFC:", unicodedata.is_normalized("NFC", train))
```

Chạy: `python gom_van_ban.py`

Kết quả kỳ vọng khi `nguon/` trống (đúng từng byte vì `random` có seed):

```
CẢNH BÁO: nguon/ trống, dùng văn bản mẫu tự sinh (lặp mẫu câu, không phải văn bản thật).
nguồn: văn bản mẫu tự sinh
vi.txt: 999903 byte, 758079 ký tự
cau_test.txt: 1000 câu (lấy từ phần KHÔNG dùng để train)
NFC: True
```

Số ký tự (758.079) ít hơn số byte (999.903) vì mỗi chữ có dấu tốn 2–3 byte UTF-8 (mục 3 Bài giảng 1). Với văn bản thật, dòng đầu là `nguồn: N tệp trong nguon/` và hai số này khác đi.

Tự kiểm tra:

- `NFC: True`. Nếu ra `False`, bạn đã sửa mất dòng `unicodedata.normalize` trong `lam_sach`.
- Mở `du_lieu/cau_test.txt`: đúng 1.000 dòng, mỗi dòng một câu, không dòng trống. Kiểm bằng `wc -l du_lieu/cau_test.txt`.
- Với dữ liệu mẫu, 122 trong 1.000 câu test xuất hiện nguyên văn trong `vi.txt` (ví dụ "Mọi người đều rất vui."), vì văn bản mẫu lặp mẫu câu. Kiểm bằng `sum(c in v for c in cau)`. Đây là lý do số đo trên dữ liệu mẫu đẹp hơn văn bản thật.

### Bước 1 — bpe.py: get\_stats, merge và lớp Tokenizer

Mục tiêu: một file `bpe.py` chứa toàn bộ tokenizer. Chạy riêng file này thì nó tự kiểm `get_stats` và `merge` bằng chuỗi `aaabdaaabac` ở mục 4 Bài giảng 1.

File có 6 phần, mỗi phần ứng với một mục của Bài giảng 1:

1. `get_stats`, `merge`: giống hệt mục 4, chỉ thêm tham số `w` (số lần một mẩu lặp lại) để Bước 2 chạy nhanh.
2. `GPT4_SPLIT`: regex tách kiểu GPT-4 ở mục 6. BPE chỉ gộp **trong** từng mẩu, nên không bao giờ tạo token vắt qua dấu cách hay dấu câu.
3. `train`: lặp 500 lần "đếm cặp, lấy cặp nhiều nhất, gộp". Thứ tự học được ghi vào `self.merges`.
4. `encode`: với từng mẩu, gộp cặp có **id merge nhỏ nhất** trước (cặp được học sớm nhất), tới khi không còn cặp nào gộp được (mục 4).
5. `register_special_tokens` và `encode(..., allowed_special="all")`: cắt special token ra **trước** regex (mục 7).
6. `decode`, `save`, `load`: decode là nối bytes rồi `.decode("utf-8", errors="replace")` (mục 5). File `.model` chỉ lưu regex, special token và danh sách merge theo thứ tự; vocab dựng lại được từ đó.

```python
# bpe.py — tokenizer BPE cấp byte, viết lại theo minbpe (RegexTokenizer), có regex kiểu GPT-4
import regex as re          # pip install regex; module re chuẩn không hiểu \p{L}
from collections import Counter

GPT4_SPLIT = r"""'(?i:[sdmt]|ll|ve|re)|[^\r\n\p{L}\p{N}]?+\p{L}+|\p{N}{1,3}| ?[^\s\p{L}\p{N}]++[\r\n]*|\s*[\r\n]|\s+(?!\S)|\s+"""


def get_stats(ids, counts=None, w=1):
    """Đếm cặp liền kề. w = số lần mẩu này lặp lại trong văn bản (mặc định 1)."""
    counts = {} if counts is None else counts
    for pair in zip(ids, ids[1:]):
        counts[pair] = counts.get(pair, 0) + w
    return counts


def merge(ids, pair, idx):
    """Thay mọi lần xuất hiện của pair (quét trái sang phải, không chồng lấn) bằng idx."""
    out, i = [], 0
    while i < len(ids):
        if i < len(ids) - 1 and ids[i] == pair[0] and ids[i + 1] == pair[1]:
            out.append(idx)
            i += 2
        else:
            out.append(ids[i])
            i += 1
    return out


class Tokenizer:
    def __init__(self, pattern=GPT4_SPLIT):
        self.pattern = pattern
        self.compiled = re.compile(pattern)
        self.merges = {}                      # (id1, id2) -> id mới
        self.special = {}                     # "<|endoftext|>" -> id
        self.vocab = {i: bytes([i]) for i in range(256)}

    # ---------- train ----------
    def train(self, text, vocab_size, verbose=False):
        assert vocab_size >= 256
        # Mẹo tăng tốc: cùng một mẩu (" người", " Việt"...) lặp hàng nghìn lần,
        # nên chỉ giữ mỗi mẩu một bản kèm số lần lặp. Kết quả giống hệt cách đếm từng mẩu.
        freq = Counter(self.compiled.findall(text))
        chunks = [list(c.encode("utf-8")) for c in freq]
        weights = list(freq.values())
        for i in range(vocab_size - 256):
            stats = {}
            for ids, w in zip(chunks, weights):
                get_stats(ids, stats, w)
            pair = max(stats, key=stats.get)
            idx = 256 + i
            chunks = [merge(ids, pair, idx) for ids in chunks]
            self.merges[pair] = idx
            self.vocab[idx] = self.vocab[pair[0]] + self.vocab[pair[1]]
            if verbose:
                print(f"merge {i + 1:3d}/{vocab_size - 256}: {pair} -> {idx} "
                      f"{self.vocab[idx]!r} đếm {stats[pair]}")

    # ---------- special token ----------
    def register_special_tokens(self, special):
        self.special = dict(special)
        for s, i in special.items():
            self.vocab[i] = s.encode("utf-8")

    # ---------- encode ----------
    def _encode_chunk(self, b):
        ids = list(b)
        while len(ids) >= 2:
            stats = get_stats(ids)
            # chọn cặp có id merge NHỎ NHẤT, tức là cặp được học sớm nhất
            pair = min(stats, key=lambda p: self.merges.get(p, float("inf")))
            if pair not in self.merges:
                break                          # không còn cặp nào gộp được
            ids = merge(ids, pair, self.merges[pair])
        return ids

    def encode_ordinary(self, text):
        out = []
        for chunk in self.compiled.findall(text):
            out.extend(self._encode_chunk(chunk.encode("utf-8")))
        return out

    def encode(self, text, allowed_special="none"):
        if allowed_special == "none" or not self.special:
            return self.encode_ordinary(text)
        # cắt theo special token TRƯỚC regex, để "<|endoftext|>" không bị tách thành "<", "|"...
        pat = "(" + "|".join(re.escape(s) for s in self.special) + ")"
        out = []
        for part in re.split(pat, text):
            if part in self.special:
                out.append(self.special[part])
            elif part:
                out.extend(self.encode_ordinary(part))
        return out

    # ---------- decode ----------
    def decode(self, ids):
        b = b"".join(self.vocab[i] for i in ids)
        return b.decode("utf-8", errors="replace")

    # ---------- save / load ----------
    def save(self, prefix):
        """prefix.model: đủ để load lại. prefix.vocab: chỉ để người đọc."""
        with open(prefix + ".model", "w", encoding="utf-8") as f:
            f.write("minbpe-vi v1\n")
            f.write(self.pattern + "\n")
            f.write(f"{len(self.special)}\n")
            for s, i in self.special.items():
                f.write(f"{s} {i}\n")
            for (a, b) in self.merges:          # dict giữ đúng thứ tự học
                f.write(f"{a} {b}\n")
        with open(prefix + ".vocab", "w", encoding="utf-8") as f:
            for idx, b in self.vocab.items():
                f.write(f"{idx}\t{b.decode('utf-8', errors='replace')!r}\n")

    @classmethod
    def load(cls, path):
        with open(path, encoding="utf-8") as f:
            assert f.readline().strip() == "minbpe-vi v1"
            tok = cls(f.readline().rstrip("\n"))
            special = {}
            for _ in range(int(f.readline())):
                s, i = f.readline().split()
                special[s] = int(i)
            idx = 256
            for line in f:
                a, b = map(int, line.split())
                tok.merges[(a, b)] = idx
                tok.vocab[idx] = tok.vocab[a] + tok.vocab[b]
                idx += 1
        tok.register_special_tokens(special)
        return tok


if __name__ == "__main__":
    # kiểm nhanh get_stats và merge bằng ví dụ ở mục 4 Bài giảng 1
    ids = list("aaabdaaabac".encode("utf-8"))
    for step in range(3):
        stats = get_stats(ids)
        pair = max(stats, key=stats.get)
        ids = merge(ids, pair, 256 + step)
        print(f"lượt {step + 1}: gộp {pair} -> {256 + step}:", ids)
    assert ids == [258, 100, 258, 97, 99], ids
    print("OK: get_stats và merge khớp bài giảng")
```

Chạy: `python bpe.py`

Kết quả kỳ vọng (khớp từng số với khối kết quả ở mục 4 Bài giảng 1):

```
lượt 1: gộp (97, 97) -> 256: [256, 97, 98, 100, 256, 97, 98, 97, 99]
lượt 2: gộp (256, 97) -> 257: [257, 98, 100, 257, 98, 97, 99]
lượt 3: gộp (257, 98) -> 258: [258, 100, 258, 97, 99]
OK: get_stats và merge khớp bài giảng
```

So với minbpe: minbpe tách thành ba lớp (`BasicTokenizer`, `RegexTokenizer`, `GPT4Tokenizer`). Lab gộp lại thành một lớp có regex, vì đó là bản dùng cho Lab 5. Nếu muốn có bản không regex, tạo `Tokenizer(r"(?s).+")`: regex này bắt cả văn bản thành một mẩu duy nhất.

Tự kiểm tra:

- Dòng cuối in `OK`. Nếu `AssertionError`, xem lại điều kiện `i < len(ids) - 1` trong `merge`: thiếu nó thì `ids[i + 1]` vượt khỏi danh sách ở phần tử cuối.
- `merge([97, 97, 97], (97, 97), 256)` phải ra `[256, 97]`, không phải `[256, 256]`. Quét trái sang phải và nhảy 2 bước sau mỗi lần gộp thì các cặp không chồng lên nhau.
- Đổi `import regex as re` thành `import re`: dòng `re.compile` báo `re.PatternError: bad escape \p at position 0` (Python 3.13; bản cũ hơn báo `re.error`). Đổi lại như cũ.

### Bước 2 — Train 500 lượt gộp

Mục tiêu: train trên `du_lieu/vi.txt` tới vocab 756 = 256 byte + 500 merge, thêm special token `<|endoftext|>` mang id 756, lưu `models/vi500.model`, in 20 merge đầu tiên.

```python
# train.py — bước 2: train 500 lượt gộp trên du_lieu/vi.txt, lưu models/vi500.model
import os
import time
from bpe import Tokenizer

text = open("du_lieu/vi.txt", encoding="utf-8").read()
n_byte = len(text.encode("utf-8"))
print("dữ liệu:", n_byte, "byte")

tok = Tokenizer()
t0 = time.time()
tok.train(text, vocab_size=256 + 500)
print(f"train xong 500 merge trong {time.time() - t0:.1f} giây")

tok.register_special_tokens({"<|endoftext|>": 756})
os.makedirs("models", exist_ok=True)
tok.save("models/vi500")

print("20 merge đầu tiên:")
for k, (pair, idx) in enumerate(list(tok.merges.items())[:20]):
    print(f"  {k + 1:2d}. {pair} -> {idx} {tok.vocab[idx]!r}")
last = list(tok.merges.items())[-1]
print("merge cuối:", last[0], "->", last[1], repr(tok.vocab[last[1]].decode("utf-8", "replace")))

ids = tok.encode(text)
print("số token:", len(ids), "| byte/token:", round(n_byte / len(ids), 2))
```

Chạy: `python train.py`

Kết quả kỳ vọng với dữ liệu mẫu (số giây tuỳ máy):

```
dữ liệu: 999903 byte
train xong 500 merge trong 0.9 giây
20 merge đầu tiên:
   1. (225, 187) -> 256 b'\xe1\xbb'
   2. (225, 186) -> 257 b'\xe1\xba'
   3. (110, 103) -> 258 b'ng'
   4. (32, 116) -> 259 b' t'
   5. (32, 99) -> 260 b' c'
   6. (32, 196) -> 261 b' \xc4'
   7. (261, 145) -> 262 b' \xc4\x91'
   8. (110, 104) -> 263 b'nh'
   9. (195, 160) -> 264 b'\xc3\xa0'
  10. (104, 256) -> 265 b'h\xe1\xbb'
  11. (195, 161) -> 266 b'\xc3\xa1'
  12. (32, 98) -> 267 b' b'
  13. (198, 176) -> 268 b'\xc6\xb0'
  14. (32, 118) -> 269 b' v'
  15. (32, 109) -> 270 b' m'
  16. (104, 195) -> 271 b'h\xc3'
  17. (105, 256) -> 272 b'i\xe1\xbb'
  18. (32, 107) -> 273 b' k'
  19. (32, 108) -> 274 b' l'
  20. (32, 115) -> 275 b' s'
merge cuối: (754, 99) -> 755 ' sóc'
số token: 264391 | byte/token: 3.78
```

Cách đọc dạng `b'...'`: đó là bytes, chưa chắc là một chữ trọn vẹn. `b'\xc4\x91'` là "đ", `b'\xc3\xa0'` là "à", `b'\xc3\xa1'` là "á", `b'\xc6\xb0'` là "ư". Còn `b'\xe1\xbb'` chỉ là 2 byte đầu của các chữ 3 byte như ệ, ộ, ờ. In riêng nó bằng `.decode("utf-8")` sẽ lỗi.

**Đọc kết quả.**

- 4 merge đầu, merge 7 và merge 8 trùng đúng với bảng ở mục 4 Bài giảng 1, dù bài giảng train trên câu báo thật. Lý do: nửa đầu `E1 BB`, `E1 BA` của nguyên dãy chữ có dấu, cặp `ng`, `nh` và " t" là những cặp dày đặc nhất của mọi văn bản tiếng Việt.
- Merge cuối là cả chữ " sóc" (từ "chăm sóc" trong mẫu câu). Với văn bản thật, các merge cuối là những từ thường gặp khác, và số đếm của merge 500 nhỏ hơn nhiều (bài giảng: 48 lần trên 258 KB).
- 3,78 byte/token là cao so với văn bản thật, vì văn bản mẫu chỉ có 1.515 mẩu khác nhau trên 198.446 mẩu. Bài giảng đo được 2,96 byte/token trên câu báo thật. Khi dùng Wikipedia, hãy kỳ vọng con số gần 3 hơn là gần 3,8.

**Vì sao train chỉ mất 0,9 giây.** `train` gom các mẩu giống nhau lại (dòng `Counter`) và đếm mỗi mẩu một lần, nhân với số lần lặp. Khi soạn bài, cách đếm thẳng trên cả 198.446 mẩu mất 188,5 giây và cho ra **đúng 500 merge đó**. Văn bản thật có nhiều mẩu khác nhau hơn, nên chậm hơn 0,9 giây; nhưng tiếng Việt chỉ có vài nghìn âm tiết, nên vẫn nhanh hơn nhiều so với đếm thẳng.

Tự kiểm tra:

- `models/vi500.model` có 504 dòng: 1 dòng phiên bản, 1 dòng regex, 1 dòng số special token, 1 dòng `<|endoftext|> 756`, 500 dòng merge. Kiểm bằng `wc -l models/vi500.model`.
- `len(tok.vocab)` bằng 757: 256 byte + 500 merge + 1 special token.
- Thử bỏ regex bằng `Tokenizer(r"(?s).+")`. Khi soạn bài: train mất 64,2 giây (cả văn bản là một mẩu, không gom được), 230 trong 500 token mới vắt qua dấu cách (ví dụ `'ng t'`, `'. N'`, `'học s'`), và 1.000 câu test tốn nhiều token hơn (3,51 so với 3,63 byte/token). Đây là lý do cần regex ở mục 6 Bài giảng 1.

### Bước 3 — Khứ hồi 1.000 câu và các ca khó

Mục tiêu: nạp tokenizer từ `models/vi500.model` (không train lại), kiểm `decode(encode(x)) == x` trên 1.000 câu của `cau_test.txt`, rồi trên 5 chuỗi khó và một chuỗi có special token. Nạp từ file cũng là cách kiểm `save`/`load`: nếu `load` dựng sai vocab, khứ hồi sẽ hỏng ngay.

```python
# test_roundtrip.py — bước 3: kiểm decode(encode(x)) == x trên 1.000 câu, rồi các ca khó
import unicodedata
from bpe import Tokenizer

tok = Tokenizer.load("models/vi500.model")          # nạp từ file, không train lại
cau = [c for c in open("du_lieu/cau_test.txt", encoding="utf-8").read().split("\n") if c]

dung, sai, n_tok, n_byte = 0, [], 0, 0
for c in cau:
    ids = tok.encode(c)
    if tok.decode(ids) == c:
        dung += 1
    else:
        sai.append(c)
    n_tok += len(ids)
    n_byte += len(c.encode("utf-8"))
print(f"khứ hồi: {dung}/{len(cau)} câu đúng")
print(f"1.000 câu test: {n_byte} byte -> {n_tok} token, {n_byte / n_tok:.2f} byte/token")
for c in sai[:3]:
    print("  SAI:", repr(c))

# Các ca khó: chữ chưa gặp khi train, NFD, emoji, xuống dòng, special token
kho = [
    "Phở bò tái chín, 45.000đ/bát!!!",
    unicodedata.normalize("NFD", "Tiếng Việt viết kiểu tổ hợp"),
    "東京 và 🍜 cũng phải khứ hồi được",
    "Dòng 1\n\n  Dòng 2\tcó tab",
    "I'VE   done it.",
]
for s in kho:
    ids = tok.encode(s)
    print(f"{'OK ' if tok.decode(ids) == s else 'SAI'} {len(s.encode('utf-8')):3d} byte -> {len(ids):3d} token  {s!r}")

nfc = "Tiếng Việt viết kiểu tổ hợp"
print(f"cùng câu ở dạng NFC: {len(nfc.encode('utf-8'))} byte -> {len(tok.encode(nfc))} token")

s = "Hết bài.<|endoftext|>Bài mới"
print("special, cho phép  :", tok.encode(s, allowed_special="all")[-6:])
print("special, coi là chữ:", len(tok.encode(s)), "token")
assert tok.decode(tok.encode(s, allowed_special="all")) == s
print("special khứ hồi: OK")
```

Chạy: `python test_roundtrip.py`

Kết quả kỳ vọng với dữ liệu mẫu:

```
khứ hồi: 1000/1000 câu đúng
1.000 câu test: 79955 byte -> 21999 token, 3.63 byte/token
OK   38 byte ->  26 token  'Phở bò tái chín, 45.000đ/bát!!!'
OK   51 byte ->  44 token  'Tiếng Việt viết kiểu tổ hợp'
OK   49 byte ->  26 token  '東京 và 🍜 cũng phải khứ hồi được'
OK   26 byte ->  22 token  'Dòng 1\n\n  Dòng 2\tcó tab'
OK   15 byte ->  14 token  "I'VE   done it."
cùng câu ở dạng NFC: 39 byte -> 14 token
special, cho phép  : [428, 46, 756, 66, 428, 518]
special, coi là chữ: 21 token
special khứ hồi: OK
```

**Đọc kết quả.**

- 1.000/1.000 là điều kiện bắt buộc, không phải điểm cộng. BPE cấp byte luôn khứ hồi được, kể cả chữ Hán và emoji chưa từng gặp: chúng rơi về từng byte lẻ (mục 5 Bài giảng 1). Chỉ cần một câu sai là code có lỗi.
- 1.000 câu test cho 3,63 byte/token, thấp hơn 3,78 trên chính tệp train. Tokenizer luôn nén tốt nhất trên văn bản nó được train.
- Cùng một câu, dạng NFD tốn 44 token, dạng NFC chỉ 14. NFD vẫn khứ hồi đúng, nhưng dấu rời không khớp merge nào đã học trên dữ liệu NFC. Vì vậy cần chuẩn hoá NFC trước khi encode (mục 2 Bài giảng 1).
- Câu có `<|endoftext|>`: cho phép special thì nó là một id 756 duy nhất (giữa `46` là dấu chấm và `66` là chữ B). Không cho phép thì cả câu thành 21 token, vì chuỗi bị tách như chữ thường. Khác với `tiktoken`, bản này không báo lỗi khi gặp special token ở chế độ mặc định (mục 7).

Tự kiểm tra:

- `tok.decode([256])` in ra `�`: id 256 là nửa chữ `E1 BB`. `tok.decode([256, 135])` in ra `ệ`, vì đủ 3 byte `E1 BB 87`.
- Đổi `errors="replace"` trong `decode` thành mặc định rồi gọi `tok.decode([256])`: Python báo `UnicodeDecodeError: 'utf-8' codec can't decode bytes in position 0-1: unexpected end of data`. Đổi lại như cũ.
- Khứ hồi đúng chưa chứng minh `encode` đúng. Khi soạn bài, sửa `_encode_chunk` cho gộp cặp **đếm nhiều nhất** trong chuỗi thay vì cặp có id merge nhỏ nhất: vẫn 1.000/1.000 khứ hồi, nhưng 982 câu ra dãy id khác, tổng 27.414 token thay vì 21.999 (nhiều hơn 25%). Vậy hãy giữ con số 21.999 (hoặc số của bạn) làm mốc để so khi sửa code.

### Bước 4 — So số token Việt–Anh với tiktoken

Mục tiêu: đếm token của 10 cặp câu cùng nghĩa qua 3 tokenizer: tokenizer tự viết (756 mục), `cl100k_base` (GPT-4, GPT-3.5) và `o200k_base` (GPT-4o trở đi). Ghi bảng ra `so_sanh.md`. 5 cặp đầu là 5 cặp ở mục 9 Bài giảng 1, nên hai cột tiktoken phải khớp bảng ở đó.

```python
# so_sanh.py — bước 4: đếm token 10 cặp câu Việt–Anh qua 3 tokenizer, ghi so_sanh.md
from bpe import Tokenizer

PAIRS = [
    ("Hà Nội là thủ đô của Việt Nam, nằm bên bờ sông Hồng.",
     "Hanoi is the capital of Vietnam, located on the bank of the Red River."),
    ("Mô hình ngôn ngữ dự đoán từ tiếp theo dựa trên các từ đứng trước.",
     "A language model predicts the next word based on the preceding words."),
    ("Hôm nay trời mưa to nên tôi ở nhà đọc sách và uống trà.",
     "It is raining heavily today, so I stay home reading books and drinking tea."),
    ("Giá xăng tăng khiến chi phí vận chuyển hàng hoá cũng tăng theo.",
     "Rising fuel prices make the cost of transporting goods increase as well."),
    ("Học sinh cần ngủ đủ giấc để có sức khoẻ tốt và học tập hiệu quả.",
     "Students need enough sleep to stay healthy and study effectively."),
    ("Bà ngoại tôi trồng một vườn rau sạch sau nhà.",
     "My grandmother grows a clean vegetable garden behind the house."),
    ("Năm 2025, thành phố có khoảng 9.000.000 người.",
     "In 2025, the city had about 9,000,000 people."),
    ("Người nông dân lo lắng vì mùa khô năm nay kéo dài.",
     "Farmers are worried because this year's dry season is lasting longer."),
    ("Tokenizer biến văn bản thành dãy số nguyên.",
     "A tokenizer turns text into a sequence of integers."),
    ("Em có thể giải thích lại phần attention được không?",
     "Could you explain the attention part again?"),
]

cot = {"tự viết (756)": Tokenizer.load("models/vi500.model").encode}
try:
    import tiktoken
    for name in ["cl100k_base", "o200k_base"]:
        cot[name] = tiktoken.get_encoding(name).encode   # lần đầu sẽ tải file BPE về máy
except Exception as e:                                    # chưa cài, hoặc không tải được file
    print("Không dùng được tiktoken:", type(e).__name__, "- hai cột đó ghi 'tự đo'")
    cot["cl100k_base"] = cot["o200k_base"] = None

rows, tong = [], {k: [0, 0] for k in cot}
for k, (vi, en) in enumerate(PAIRS, 1):
    o = [str(k)]
    for name, enc in cot.items():
        if enc is None:
            o += ["tự đo", "tự đo"]
            continue
        a, b = len(enc(vi)), len(enc(en))
        tong[name][0] += a
        tong[name][1] += b
        o += [str(a), str(b)]
    rows.append(o)

head = ["Cặp"] + [f"{n} {l}" for n in cot for l in ("VI", "EN")]
o = ["Tổng"]
for name in cot:
    vi, en = tong[name]
    o += ([str(vi), str(en)] if cot[name] else ["tự đo", "tự đo"])
rows.append(o)
o = ["VI/EN"]
for name in cot:
    vi, en = tong[name]
    o += ([f"{vi / en:.2f}", ""] if cot[name] else ["tự đo", ""])
rows.append(o)

md = ["| " + " | ".join(head) + " |", "|" + " --- |" * len(head)]
md += ["| " + " | ".join(r) + " |" for r in rows]
open("so_sanh.md", "w", encoding="utf-8").write("\n".join(md) + "\n")
print("\n".join(md))
vi_b = sum(len(v.encode("utf-8")) for v, e in PAIRS)
en_b = sum(len(e.encode("utf-8")) for v, e in PAIRS)
print(f"byte UTF-8: VI {vi_b}, EN {en_b}")
```

Chạy: `python so_sanh.py`

Kết quả kỳ vọng (dữ liệu mẫu, có tiktoken). Cột tự viết phụ thuộc dữ liệu train; hai cột tiktoken không phụ thuộc, nên phải ra đúng từng số:

```
| Cặp | tự viết (756) VI | tự viết (756) EN | cl100k_base VI | cl100k_base EN | o200k_base VI | o200k_base EN |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 25 | 56 | 30 | 17 | 19 | 17 |
| 2 | 32 | 54 | 33 | 13 | 21 | 13 |
| 3 | 24 | 56 | 28 | 16 | 17 | 16 |
| 4 | 29 | 59 | 28 | 14 | 17 | 14 |
| 5 | 31 | 54 | 32 | 11 | 21 | 11 |
| 6 | 20 | 49 | 25 | 11 | 15 | 11 |
| 7 | 22 | 38 | 22 | 17 | 18 | 17 |
| 8 | 23 | 58 | 26 | 14 | 17 | 13 |
| 9 | 25 | 46 | 17 | 10 | 10 | 10 |
| 10 | 27 | 36 | 16 | 8 | 11 | 8 |
| Tổng | 258 | 506 | 257 | 131 | 166 | 130 |
| VI/EN | 0.51 |  | 1.96 |  | 1.28 |  |
byte UTF-8: VI 702, EN 622
```

Nếu không dùng được tiktoken, dòng đầu là `Không dùng được tiktoken: ModuleNotFoundError - hai cột đó ghi 'tự đo'`. Cột tự viết vẫn ra đủ (258 và 506), bốn cột còn lại ghi "tự đo".

**Hai cột tiktoken được đo thế nào khi soạn bài.** Máy soạn bài bị chặn `pip install`, nên không cài được gói `tiktoken`. Thay vào đó, bài dùng đúng hai file `cl100k_base.tiktoken` và `o200k_base.tiktoken` của OpenAI (sha256 khớp với mã băm mà tiktoken kiểm), cùng regex lấy từ mã nguồn tiktoken, và một bản BPE Python thuần. Bản này cho dãy id giống hệt hàm tham chiếu `bpe_encode` trong `tiktoken/_educational.py` trên cả 20 câu. Kiểm chéo: tổng 5 cặp đầu là 151 / 71 (cl100k) và 95 / 71 (o200k), đúng bảng ở mục 9 Bài giảng 1. Bạn chạy tiktoken thật thì phải ra đúng các số này.

**Nếu máy có mạng nhưng không tải được file mã hoá** (tường lửa công ty chặn `openaipublic.blob.core.windows.net`): tải hai file sau ở một máy khác, rồi chép vào một thư mục cache.

1. Tải `https://openaipublic.blob.core.windows.net/encodings/cl100k_base.tiktoken` và `https://openaipublic.blob.core.windows.net/encodings/o200k_base.tiktoken`.
2. Tạo thư mục `tiktoken_cache/`. Đổi tên file thành mã sha1 của chính URL: cl100k\_base thành `9b5ad71b2ce5302211f9c61530b329a4922fc6a4`, o200k\_base thành `fb374d419588a4632f3f557e76b4b70aebbca790`.
3. Chạy `TIKTOKEN_CACHE_DIR=tiktoken_cache python so_sanh.py` (Windows PowerShell: `$env:TIKTOKEN_CACHE_DIR="tiktoken_cache"` rồi chạy). tiktoken thấy file trong cache, kiểm sha256, và không cần mạng nữa. Cách này đã thử khi soạn bài với hàm nạp file của tiktoken: nạp đủ 100.256 mục của cl100k\_base mà không có mạng.

**Đọc kết quả.**

- Tokenizer tự viết: tiếng Việt tốn 258 token, tiếng Anh 506 (VI/EN = 0,51). Nó chỉ học tiếng Việt, nên tiếng Anh bị cắt gần như từng chữ cái: 622 byte thành 506 token, khoảng 1,2 byte/token.
- cl100k\_base: tiếng Việt tốn gần gấp đôi tiếng Anh (1,96). o200k\_base giảm còn 1,28. Tỉ lệ trên 10 cặp thấp hơn trên 5 cặp ở mục 9 (2,13 và 1,34), vì cặp 9 và 10 có từ tiếng Anh (Tokenizer, attention) mà cả hai tokenizer đều có sẵn.
- Với cùng 702 byte tiếng Việt, tokenizer 756 mục tốn 258 token, gần bằng cl100k\_base (257) dù vocab nhỏ hơn 130 lần. o200k\_base vẫn tốt hơn (166), vì nó có 200 nghìn mục và đã thấy rất nhiều tiếng Việt thật.
- Văn bản mẫu chứa sẵn nhiều từ trong các câu này (ví dụ "Hà Nội", "học sinh", "người nông dân"). Với văn bản thật, cột tự viết VI thường cao hơn một chút, nhưng vẫn phải thấp hơn hẳn cột EN.

Tự kiểm tra:

- Mở `so_sanh.md`: 14 dòng (tiêu đề, dòng kẻ, 10 cặp, Tổng, VI/EN). Dán được thẳng vào README.
- Thử `tiktoken.get_encoding("cl100k_base").encode("a<|endoftext|>b")`. tiktoken báo `ValueError: Encountered text corresponding to disallowed special token '<|endoftext|>'.` Tokenizer của bạn thì không báo lỗi (Bước 3). Thêm `allowed_special="all"` thì tiktoken trả về 3 token, trong đó id 100257 là `<|endoftext|>`.
- Cột tự viết EN cao vì tokenizer chưa từng thấy tiếng Anh, không phải vì code sai. Kiểm: `len(tok.encode("the"))` ra 3, tức 3 byte lẻ.

### Bước 5 — Nạp lại cho Lab 5 và viết README

Mục tiêu: có một file `models/lab5.model` và một lớp `Lab4Tok` để tuần 10 dùng thẳng, rồi viết `README.md`. Lớp này có đúng giao diện của `ByteTok` ở Bài giảng 2 tuần 10: `vocab_size`, `eot`, `encode`, `decode`. Lab 5 cần vocab lớn hơn 756 (cấu hình mặc định là 8.192), nên bước này train lại với vocab lớn, lưu, nạp lại từ file và đo tốc độ. `vi500.model` giữ nguyên cho Bước 3 và 4.

File mới `tok_lab4.py`, đặt trong `week09/` cạnh `bpe.py`. Sang tuần 10, chép `bpe.py`, `tok_lab4.py` và `models/lab5.model` sang thư mục Lab 5.

```python
# tok_lab4.py — bước 5: tokenizer cho Lab 5 (tuần 10): train, lưu, nạp lại, đo tốc độ
# Dùng ở tuần 10:  from tok_lab4 import Lab4Tok;  tok = Lab4Tok("models/lab5.model")
import sys
import time
import unicodedata
from bpe import Tokenizer

class Lab4Tok:
    """Cùng giao diện với ByteTok ở Bài giảng 2 tuần 10: vocab_size, eot, encode, decode."""
    def __init__(self, path="models/lab5.model"):
        self.t = Tokenizer.load(path)
        self.vocab_size = len(self.t.vocab)          # 256 byte + số merge + 1 EOT
        self.eot = self.t.special["<|endoftext|>"]
    def encode(self, s):
        return self.t.encode(unicodedata.normalize("NFC", s))   # cùng chuẩn với lúc train
    def decode(self, ids):
        return self.t.decode(ids)

if __name__ == "__main__":
    V = int(sys.argv[1]) if len(sys.argv) > 1 else 8192   # vocab mong muốn, kể cả EOT
    text = open("du_lieu/vi.txt", encoding="utf-8").read()
    tok = Tokenizer()
    t0 = time.time()
    try:
        tok.train(text, V - 1)                   # chừa 1 id cho <|endoftext|>
    except ValueError:                           # max() trên dict rỗng: không còn cặp nào
        print(f"CẢNH BÁO: hết cặp để gộp sau {len(tok.merges)} merge, vocab sẽ nhỏ hơn {V}")
    print(f"train {len(tok.merges)} merge trong {time.time() - t0:.1f} giây")
    tok.register_special_tokens({"<|endoftext|>": 256 + len(tok.merges)})
    tok.save("models/lab5")

    lt = Lab4Tok("models/lab5.model")           # nạp lại từ file, như tuần 10 sẽ làm
    print("vocab_size:", lt.vocab_size, "| eot:", lt.eot, "| vừa uint16:", lt.vocab_size <= 65536)
    cau = [c for c in open("du_lieu/cau_test.txt", encoding="utf-8").read().split("\n") if c]
    ok = sum(lt.decode(lt.encode(c)) == c for c in cau)
    print(f"khứ hồi: {ok}/{len(cau)}")
    ids = lt.encode(cau[0]) + [lt.eot] + lt.encode(cau[1])
    print("hai câu nối bằng EOT:", len(ids), "token, EOT ở vị trí", ids.index(lt.eot))

    t0 = time.time()
    n_tok = len(lt.encode(text))
    dt = time.time() - t0
    mb = len(text.encode("utf-8")) / 1e6
    print(f"encode {mb:.2f} MB: {n_tok} token, {mb * 1e6 / n_tok:.2f} byte/token, "
          f"{dt:.1f} giây ({mb / dt:.2f} MB/giây)")
    print(f"ước tính 30 MB: khoảng {30 / (mb / dt) / 60:.0f} phút")
```

Chạy: `python tok_lab4.py` (vocab 8.192, mặc định), hoặc `python tok_lab4.py 4096` để chọn vocab khác.

Kết quả kỳ vọng với dữ liệu mẫu (số giây tuỳ máy):

```
CẢNH BÁO: hết cặp để gộp sau 1868 merge, vocab sẽ nhỏ hơn 8192
train 1868 merge trong 2.6 giây
vocab_size: 2125 | eot: 2124 | vừa uint16: True
khứ hồi: 1000/1000
hai câu nối bằng EOT: 29 token, EOT ở vị trí 17
encode 1.00 MB: 198446 token, 5.04 byte/token, 2.4 giây (0.42 MB/giây)
ước tính 30 MB: khoảng 1 phút
```

Với `python tok_lab4.py 1024`: không có cảnh báo, `train 767 merge trong 1.4 giây`, `vocab_size: 1024 | eot: 1023`, khứ hồi 1000/1000, 4,79 byte/token.

**Đọc kết quả.**

- Cảnh báo ở dòng đầu là do dữ liệu mẫu, không phải lỗi code. Văn bản mẫu chỉ có 1.515 mẩu khác nhau (Bước 2). Sau 1.868 merge, mỗi mẩu đã thành đúng 1 token: 198.446 token bằng đúng 198.446 mẩu. Không còn cặp nào để đếm, nên `max()` báo `ValueError: max() iterable argument is empty`. Script bắt lỗi này và lưu những merge đã học.
- Văn bản thật có nhiều mẩu khác nhau hơn hẳn, nên thường đủ cặp cho 8.192. Khi soạn bài chưa đo được trên văn bản thật. Thời gian train 8.191 merge sẽ lâu hơn nhiều so với 2,6 giây; hãy tự đo và ghi vào README.
- Dùng vocab nào thì Lab 5 phải đặt `vocab_size` bằng đúng `lt.vocab_size`, không để cứng 8.192. Với dữ liệu mẫu, con số đó là 2.125.
- 5,04 byte/token là quá đẹp, vì mỗi mẩu lặp lại đã có token riêng. Mô hình train trên dữ liệu này sẽ chỉ học lại các mẫu câu. Lab 5 cần Wikipedia thật, và tokenizer nên train lại trên chính văn bản đó.
- Tốc độ encode khoảng 0,4 MB/giây, tức 30 MB mất khoảng 1 phút trên máy soạn bài. Đây là số trên dữ liệu mẫu. Văn bản thật có từ dài, số và ký tự lạ hơn, nên hãy đo lại với 2 MB trước khi tokenize cả bộ, như tuần 10 hướng dẫn.

**README.** Viết `README.md` để một người khác đọc 2 phút là biết bạn đã làm gì, đạt số nào, và chạy lại được. Mọi số trong README phải là số trên máy của bạn, chép từ màn hình, không chép từ bài này. README có đủ 7 mục, theo thứ tự:

1. **Mục tiêu và dữ liệu.** Một đoạn: nguồn văn bản (Wikipedia, tự gom hay văn bản mẫu), số byte của `vi.txt`, NFC, 1.000 câu test lấy ngoài phần train.
2. **Máy và môi trường.** Phiên bản Python, `regex`, `tiktoken`. Ghi rõ tiktoken có chạy được không, hay phải nạp file từ cache.
3. **Tokenizer.** Regex GPT-4, 500 merge, `<|endoftext|>` = 756, định dạng file `.model` (4 dòng đầu rồi danh sách merge).
4. **Bảng số đo.** Theo mẫu bên dưới.
5. **So sánh Việt–Anh.** Dán `so_sanh.md`, kèm 2 câu: tỉ lệ VI/EN của từng tokenizer và vì sao khác nhau.
6. **Tokenizer cho Lab 5.** `vocab_size`, `eot`, byte/token và MB/giây do `tok_lab4.py` in ra. Nếu có cảnh báo hết cặp, ghi số merge thực tế.
7. **Cách chạy lại.** Thứ tự lệnh: `gom_van_ban.py`, `bpe.py`, `train.py`, `test_roundtrip.py`, `so_sanh.py`, `tok_lab4.py`.

Mẫu bảng số đo cho mục 4. Số đã điền là số thật khi soạn bài, trên dữ liệu mẫu; hãy thay bằng số của bạn.

```markdown
## Bảng số đo

| Số đo | Giá trị | Ghi chú |
|---|---|---|
| Dữ liệu train | 999.903 byte, 758.079 ký tự, NFC | văn bản mẫu tự sinh |
| Thời gian train 500 merge | 0,9 giây | cpu |
| Merge cuối | (754, 99) -> 755 ' sóc' | |
| Byte/token trên tệp train | 3,78 | |
| Khứ hồi 1.000 câu test | 1000/1000 | nạp từ models/vi500.model |
| Byte/token trên 1.000 câu test | 3,63 | 79.955 byte -> 21.999 token |
| VI/EN, tự viết / cl100k / o200k | 0,51 / 1,96 / 1,28 | 10 cặp, so_sanh.md |
| Tokenizer Lab 5 | vocab 2.125, eot 2.124 | hết cặp sau 1.868 merge |
| Tốc độ encode | 0,42 MB/giây | ước 30 MB: khoảng 1 phút |
```

Tự kiểm tra:

- `wc -l models/lab5.model` ra 4 + số merge. Khi soạn bài: 1.872 dòng (4 + 1.868).
- Mở một Python mới, chạy `from tok_lab4 import Lab4Tok; t = Lab4Tok(); print(t.vocab_size, t.eot)`. Phải in đúng hai số của bạn mà không train lại. Khối `if __name__ == "__main__"` giữ cho việc import không chạy train.
- Mỗi số trong README tìm được trên màn hình một lần chạy của bạn, hoặc trong `so_sanh.md`.

### Nếu bị kẹt

Bảng này chỉ gồm lỗi riêng của Lab 4. Lỗi chung về UTF-8, BPE, attention nằm ở bảng "Lỗi thường gặp" sau phần Bài tập. Các thông báo lỗi và con số trong bảng đã gặp thật khi soạn bài, trừ dòng lỗi kết nối tiktoken (lấy từ mã nguồn tiktoken).

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| `re.PatternError: bad escape \p at position 0` khi import `bpe.py` | Viết `import re` thay cho `import regex as re`; module `re` chuẩn không hiểu `\p{L}` | Cài `regex`, giữ dòng import như Bước 1 |
| `ModuleNotFoundError: No module named 'regex'` dù đã cài | Cài vào Python hệ thống, nhưng chạy bằng venv (hoặc ngược lại) | `source .venv/bin/activate` rồi `pip install regex tiktoken` |
| `AssertionError: chỉ có N câu ngoài phần train` khi chạy `gom_van_ban.py` | `nguon/` có dưới 1,2 MB văn bản, không đủ 1.000 câu sau mốc 1 MB | Thêm văn bản, hoặc để `nguon/` trống để dùng văn bản mẫu |
| `UnicodeDecodeError: 'charmap' codec can't decode byte 0x90 ...` | Mở file thiếu `encoding="utf-8"`; Windows khi đó đọc bằng cp1252 | Thêm `encoding="utf-8"` vào mọi lệnh `open` |
| `FileNotFoundError: [Errno 2] No such file or directory: 'models/vi500.model'` | Chạy `test_roundtrip.py` hoặc `so_sanh.py` trước `train.py` | Chạy `train.py` trước |
| Train 500 merge mất hơn 1 phút thay vì dưới 1 giây | Bỏ dòng `Counter`, đếm từng mẩu (188,5 giây); hoặc dùng regex `(?s).+` (64,2 giây) | Giữ `Counter` và tham số `w` như Bước 1 |
| Khứ hồi 1000/1000, nhưng 1.000 câu test ra 27.414 token thay vì 21.999 | `_encode_chunk` gộp cặp đếm nhiều nhất thay vì cặp có id merge nhỏ nhất | Dùng `min(stats, key=lambda p: self.merges.get(p, float("inf")))` |
| Câu chép từ PDF hoặc macOS tốn gấp 3 token (44 so với 14) | Văn bản ở dạng NFD, dấu rời không khớp merge nào | Chuẩn hoá NFC trước khi encode; `Lab4Tok.encode` tự làm việc này |
| `Không dùng được tiktoken: ModuleNotFoundError` | Chưa cài tiktoken trong venv đang chạy | `pip install tiktoken`. Không cài được thì vẫn nộp cột tự viết, ghi rõ trong README |
| `get_encoding` báo lỗi kết nối (`requests.exceptions.ConnectionError`) | Không tải được file mã hoá từ `openaipublic.blob.core.windows.net` | Tải file ở máy khác, đặt vào `TIKTOKEN_CACHE_DIR` theo 3 bước ở Bước 4 |
| `ValueError: Encountered text corresponding to disallowed special token` | tiktoken mặc định cấm special token nằm trong văn bản | Là special thật: `allowed_special="all"`. Chỉ là chữ: `disallowed_special=()` |
| `ValueError: max() iterable argument is empty` khi train vocab lớn | Mọi mẩu đã thành 1 token, hết cặp để gộp (dữ liệu mẫu: sau 1.868 merge) | Dùng `tok_lab4.py` (bắt lỗi này), hoặc thêm văn bản thật |
| `KeyError` mang tên special token khi tạo `Lab4Tok` | Lưu model trước khi gọi `register_special_tokens` | Gọi `register_special_tokens` rồi mới `save`, như `tok_lab4.py` |
| `KeyError: 9999` khi decode | Đưa id của tokenizer khác (ví dụ cl100k\_base) vào `decode` của bạn | Mỗi tokenizer chỉ decode id do chính nó sinh ra |

### Tiêu chí đạt

Lab đạt khi mọi dòng dưới đây đạt. Cột cuối là số đã chạy thật khi soạn bài, trên dữ liệu mẫu, để bạn so. Với văn bản thật, các số byte/token và cột tự viết sẽ khác; ngưỡng đạt vẫn giữ nguyên.

| Bước | Tiêu chí | Ngưỡng đạt | Số khi soạn bài |
| --- | --- | --- | --- |
| 0 | Dữ liệu đúng chuẩn | `vi.txt` từ 0,99 đến 1,0 MB, kiểm NFC in `True`; `cau_test.txt` đúng 1.000 dòng | 999.903 byte; `True`; 1.000 |
| 1 | `get_stats`, `merge` đúng | `python bpe.py` in 3 lượt khớp bài giảng và dòng `OK` | `OK` |
| 2 | Train đúng 500 merge | `vi500.model` 504 dòng; `len(tok.vocab)` = 757 | 504; 757; 0,9 giây |
| 3 | Khứ hồi | 1000/1000 câu test; 5 ca khó đều `OK`; special token khứ hồi `OK` | 1000/1000; 21.999 token, 3,63 byte/token |
| 3 | Encode đúng thứ tự merge | Số token trên 1.000 câu test là mốc ghi trong README; sửa code mà số này tăng là có lỗi | 21.999 |
| 4 | So sánh Việt–Anh | `so_sanh.md` 14 dòng; tổng VI của tokenizer tự viết thấp hơn tổng EN | 258 so với 506 |
| 4 | Hai cột tiktoken đúng | 5 cặp đầu: cl100k\_base 151 / 71, o200k\_base 95 / 71. Không có tiktoken thì ghi lý do trong README | 10 cặp: 257 / 131 và 166 / 130 |
| 5 | Tokenizer cho Lab 5 | `Lab4Tok()` nạp từ file không train lại; khứ hồi 1000/1000; `vocab_size` từ 1.024 trở lên và không quá 65.536 | 2.125 (hết cặp sau 1.868 merge); 1000/1000 |
| 5 | README đủ mục | Đủ 7 mục ở Bước 5, bảng số đo điền bằng số của bạn | — |

## Bài tập có lời giải

Mười ba bài. Bài 1–12 đi từ dễ đến khó: Bài 1–5 thuộc Bài giảng 1 (tokenizer), Bài 6–12 thuộc Bài giảng 2 (attention). Bài 13 (Vừa) bổ sung cho Bài giảng 1: BPE cấp byte trên chữ có dấu. Làm trên giấy trước, máy tính bỏ túi được phép. Hầu hết bài có code kiểm tra chạy trên CPU, chỉ cần `numpy` và `regex` (không cần PyTorch). Chỉ xem lời giải sau khi đã có đáp số của mình. Mọi con số trong lời giải đã được kiểm lại bằng Python 3 và NumPy 2.x; riêng số token ở Bài 5 lấy từ phép đo thật ở Bài giảng 1, mục 9. Ký hiệu giống hai bài giảng: B, T, C, V, d là số chiều mỗi head (head\_size).

### Bài 1 (Dễ) — Byte UTF-8 của "Đường"

(a) Liệt kê các code point NFC của chữ "Đường". `len("Đường")` trả về bao nhiêu? (b) Mã hoá tay "ờ" (U+1EDD) và "Đ" (U+0110) sang byte theo bảng ở Bài giảng 1, mục 3. (c) Cả chữ tốn bao nhiêu byte? (d) Ở dạng NFD thì bao nhiêu code point, bao nhiêu byte?

**Lời giải.**

Code point: Đ U+0110, ư U+01B0, ờ U+1EDD, n U+006E, g U+0067. Có 5 code point, nên `len("Đường")` = 5.

Chữ "ờ": 0x1EDD nằm trong U+0800–U+FFFF, cần 3 byte.

1. Viết 16 bit: 1EDD = `0001 1110 1101 1101`.
2. Cắt 4 + 6 + 6 bit: `0001` | `111011` | `011101`.
3. Gắn tiền tố: `1110 0001` = 0xE1 = 225; `10 111011` = 0xBB = 187; `10 011101` = 0x9D = 157.

Chữ "Đ": 0x0110 nằm trong U+0080–U+07FF, cần 2 byte. Viết 11 bit: `00100` | `010000`. Gắn tiền tố: `110 00100` = 0xC4 = 196; `10 010000` = 0x90 = 144. Làm tương tự, ư (U+01B0) cho 198 176.

Tổng NFC: 2 + 2 + 3 + 1 + 1 = **9 byte**: `[196, 144, 198, 176, 225, 187, 157, 110, 103]`. 5 ký tự mà 9 byte.

NFD: "Đ" không tách được (gạch ngang của Đ không phải dấu rời trong Unicode). "ư" tách thành `u` + dấu móc U+031B; "ờ" tách thành `o` + U+031B + dấu huyền U+0300. Kết quả **8 code point, 12 byte**, mỗi dấu rời tốn 2 byte.

Để ý "ờ" bắt đầu bằng E1 BB, giống hệt "ệ". Đó là lý do lượt gộp đầu tiên trên tiếng Việt ở mục 4 là cặp (225, 187).

```python
import unicodedata

for form in ["NFC", "NFD"]:
    t = unicodedata.normalize(form, "Đường")
    b = t.encode("utf-8")
    print(form, len(t), " ".join(f"U+{ord(c):04X}" for c in t))
    print("    ", list(b), "| số byte:", len(b))
```

Kết quả (đã chạy):

```
NFC 5 U+0110 U+01B0 U+1EDD U+006E U+0067
     [196, 144, 198, 176, 225, 187, 157, 110, 103] | số byte: 9
NFD 8 U+0110 U+0075 U+031B U+006F U+031B U+0300 U+006E U+0067
     [196, 144, 117, 204, 155, 111, 204, 155, 204, 128, 110, 103] | số byte: 12
```

### Bài 2 (Dễ) — Đếm cặp và gộp BPE bằng tay

Chuỗi `nhanh nhanh nhanh` (n = 110, h = 104, a = 97, dấu cách = 32). (a) Viết dãy byte và đếm mọi cặp liền kề. (b) Làm lượt gộp 1. (c) Đếm lại và làm lượt 2. Gặp hoà thì chọn thế nào? (d) Làm lượt 3. Token 258 là chuỗi gì? Dãy nén được bao nhiêu lần?

**Lời giải.**

Dãy có 17 byte: `110 104 97 110 104 32 110 104 97 110 104 32 110 104 97 110 104`.

Đếm cặp (tổng 16 cặp = 17 − 1):

| Cặp | Chuỗi | Số đếm |
| --- | --- | --- |
| (110, 104) | `nh` | 6 |
| (104, 97) | `ha` | 3 |
| (97, 110) | `an` | 3 |
| (104, 32) | ` h  ` | 2 |
| (32, 110) | `  n ` | 2 |

Mỗi chữ "nhanh" có hai lần `nh`, ba chữ cho 6. Cộng cột số đếm: 6 + 3 + 3 + 2 + 2 = 16, đúng số cặp.

**Lượt 1**: gộp (110, 104) → 256 = `nh`. Dãy còn 11 token: `256 97 256 32 256 97 256 32 256 97 256`.

**Lượt 2**: đếm lại được (256, 97) = 3, (97, 256) = 3, (256, 32) = 2, (32, 256) = 2. Hai cặp đầu hoà nhau. Code của mục 4 dùng `max`, trả về cặp gặp trước khi quét dãy, tức (256, 97). Gộp thành 257 = `nha`. Dãy còn 8 token: `257 256 32 257 256 32 257 256`.

**Lượt 3**: (257, 256) = 3 là lớn nhất → 258 = `nha` + `nh` = `nhanh`. Dãy còn 5 token: `258 32 258 32 258`. Nén 17 / 5 = **3,4 lần**.

Nếu lượt 2 chọn (97, 256) thì token 257 là `anh`, và lượt 3 vẫn ra `nhanh` (= `nh` + `anh`). Cách phá hoà đổi id trung gian, không đổi kết quả cuối ở ví dụ này.

```python
# dùng lại get_stats và merge của Bài giảng 1, mục 4
ids = list("nhanh nhanh nhanh".encode("utf-8"))
print("ban đầu:", len(ids), "token")
for step in range(3):
    stats = get_stats(ids)
    pair = max(stats, key=stats.get)
    ids = merge(ids, pair, 256 + step)
    print(f"lượt {step + 1}: {pair} (đếm {stats[pair]}) -> {256 + step}:", ids)
```

Kết quả (đã chạy):

```
ban đầu: 17 token
lượt 1: (110, 104) (đếm 6) -> 256: [256, 97, 256, 32, 256, 97, 256, 32, 256, 97, 256]
lượt 2: (256, 97) (đếm 3) -> 257: [257, 256, 32, 257, 256, 32, 257, 256]
lượt 3: (257, 256) (đếm 3) -> 258: [258, 32, 258, 32, 258]
```

### Bài 3 (Dễ) — Encode và decode bằng tay

Dùng bảng `merges` đã học từ `aaabdaaabac` ở Bài giảng 1, mục 4: (97, 97) → 256, (256, 97) → 257, (257, 98) → 258. (a) Encode `aaab`, `aaaab`, `baaa`. (b) Decode `[258, 100, 258, 97, 99]`. (c) Decode `[86, 105, 225, 187]` với `errors="replace"` ra gì? Vì sao?

**Lời giải.**

Quy tắc encode: chuyển sang byte, rồi lặp: trong các cặp đang có, gộp cặp có **id merge nhỏ nhất**. Dừng khi không cặp nào nằm trong `merges`.

- `aaab` = `97 97 97 98`. Cặp (97, 97) có id 256, nhỏ nhất → `256 97 98`. Cặp (256, 97) có id 257 → `257 98`. Cặp (257, 98) có id 258 → **`[258]`**, 1 token.
- `aaaab` = `97 97 97 97 98`. Gộp 256 quét trái sang phải → `256 256 98`. Cặp (256, 256) và (256, 98) đều không có trong `merges` → dừng: **`[256, 256, 98]`**, 3 token. Chuỗi chứa `aaab` mà không ra token 258: BPE không tìm đoạn khớp dài nhất, nó chỉ diễn lại các phép gộp theo thứ tự.
- `baaa` = `98 97 97 97` → `98 256 97` → **`[98, 257]`**, 2 token.

Decode: tra `vocab`: 256 = `aa`, 257 = `aaa`, 258 = `aaab`. Nối `aaab` + `d` + `aaab` + `a` + `c` = `aaabdaaabac`, đúng chuỗi train.

`[86, 105, 225, 187]` là `V`, `i`, rồi E1 BB. Byte E1 báo "ký tự này dài 3 byte" nhưng chỉ có 2. Giải mã ra **`Vi�`**. Thêm hai id kế tiếp 135, 116 thì ra `Việt`. Vì vậy phải nối bytes của cả dãy rồi mới decode, không decode từng token rời.

```python
# dùng lại get_stats, merge của Bài giảng 1, mục 4
merges = {(97, 97): 256, (256, 97): 257, (257, 98): 258}
vocab = {i: bytes([i]) for i in range(256)}
for (a, b), idx in merges.items():
    vocab[idx] = vocab[a] + vocab[b]

def encode(text):
    ids = list(text.encode("utf-8"))
    while len(ids) >= 2:
        stats = get_stats(ids)
        pair = min(stats, key=lambda p: merges.get(p, float("inf")))  # merge học sớm nhất
        if pair not in merges:
            break
        ids = merge(ids, pair, merges[pair])
    return ids

def decode(ids):
    return b"".join(vocab[i] for i in ids).decode("utf-8", errors="replace")

for t in ["aaab", "aaaab", "baaa"]:
    print(t, "->", encode(t))
print(decode([258, 100, 258, 97, 99]))
print(decode([86, 105, 225, 187]), decode([86, 105, 225, 187, 135, 116]))
```

Kết quả (đã chạy):

```
aaab -> [258]
aaaab -> [256, 256, 98]
baaa -> [98, 257]
aaabdaaabac
Vi� Việt
```

### Bài 4 (Vừa) — Cỡ vocab và số tham số embedding

Model của Lab 5 có 6 khối, C = 384. Mỗi khối có khoảng 12C² tham số (attention 4C², MLP 8C²; bỏ qua bias và LayerNorm). (a) Thân model (6 khối) có bao nhiêu tham số? (b) Với V = 756, 4.096 và 200.019, tính bảng embedding token V × C và phần trăm của nó trong tổng, khi lớp output dùng chung trọng số với embedding (tied) và khi không (untied). (c) Thêm 3 special token cho chat thì tốn thêm bao nhiêu tham số? (d) Kiểm con số "embedding chiếm khoảng 31% GPT-2 small" ở mục 8.

**Lời giải.**

Mỗi khối: 12 × 384² = 1.769.472. Thân 6 khối: **10.616.832** tham số, không phụ thuộc V.

| V | Embedding V × C | Tổng (tied) | % embedding | Tổng (untied) | % embedding + output |
| --- | --- | --- | --- | --- | --- |
| 756 (Lab 4) | 290.304 | 10.907.136 | 2,7% | 11.197.440 | 5,2% |
| 4.096 | 1.572.864 | 12.189.696 | 12,9% | 13.762.560 | 22,9% |
| 200.019 (o200k\_base) | 76.807.296 | 87.424.128 | 87,9% | 164.231.424 | 93,5% |

Với o200k, gần 88% tham số nằm trong một bảng tra, và phần lớn hàng của bảng hiếm khi được train vì tập tiếng Việt nhỏ không chứa các token đó. Model nhỏ nên dùng vocab vài trăm đến vài nghìn.

Thêm 3 special token = thêm 3 hàng: 3 × 384 = **1.152** tham số (tied) hoặc 2.304 (untied). Con số nhỏ, nhưng phải nới cả embedding lẫn lớp output, nếu không id mới sẽ vượt chỉ số bảng.

GPT-2 small: embedding token 50.257 × 768 = 38.597.376; embedding vị trí 1.024 × 768 = 786.432; tổng model 124.439.808 (tied). Tỉ lệ 38.597.376 / 124.439.808 = **31,0%**, khớp mục 8.

```python
C, n_layer = 384, 6
body = n_layer * 12 * C * C          # attention 4C² + MLP 8C² mỗi khối
print("thân model:", f"{body:,}")
for V in [756, 4096, 200019]:
    emb = V * C
    tied, untied = body + emb, body + 2 * emb
    print(f"V={V:7d} emb={emb:11,} tied={tied:12,} ({emb / tied:.1%}) "
          f"untied={untied:12,} ({2 * emb / untied:.1%})")
print(f"GPT-2: {50257 * 768:,} / 124,439,808 = {50257 * 768 / 124_439_808:.1%}")
```

Kết quả (đã chạy):

```
thân model: 10,616,832
V=    756 emb=    290,304 tied=  10,907,136 (2.7%) untied=  11,197,440 (5.2%)
V=   4096 emb=  1,572,864 tied=  12,189,696 (12.9%) untied=  13,762,560 (22.9%)
V= 200019 emb= 76,807,296 tied=  87,424,128 (87.9%) untied= 164,231,424 (93.5%)
GPT-2: 38,597,376 / 124,439,808 = 31.0%
```

### Bài 5 (Vừa) — Vì sao tiếng Việt tốn token

(a) Đếm ký tự và byte UTF-8 của cặp câu đầu tiên ở Bài giảng 1, mục 9: "Hà Nội là thủ đô của Việt Nam, nằm bên bờ sông Hồng." và bản tiếng Anh. (b) Dùng số token đo thật trong bảng mục 9 (5 cặp câu). Giá giả định 2 đô la cho 1 triệu token input. Một tài liệu tiếng Anh 1 triệu token, bản dịch tiếng Việt tốn bao nhiêu qua mỗi tokenizer? Context 128k token chứa được bao nhiêu nội dung, tính theo token tiếng Anh tương đương? (c) Tệp thử 257.669 byte ở mục 9 thành bao nhiêu token với tokenizer Lab 4 (2,96 byte/token), cl100k\_base (2,62) và o200k\_base (4,18)? (d) Nêu hai nguyên nhân.

**Lời giải.**

Câu Việt: 52 ký tự, 72 byte (1,385 byte/ký tự). Câu Anh: 70 ký tự, 70 byte (đúng 1 byte/ký tự). Câu Việt ngắn hơn về ký tự nhưng dài hơn về byte.

| Tokenizer | VI / EN | Chi phí bản VI (đô la) | Context 128k chứa được |
| --- | --- | --- | --- |
| GPT-2 | 274 / 72 = 3,81 | 7,61 | \~33,6k token-EN |
| cl100k\_base | 151 / 71 = 2,13 | 4,25 | \~60,2k token-EN |
| o200k\_base | 95 / 71 = 1,34 | 2,68 | \~95,7k token-EN |

Bản tiếng Anh tốn 2 đô. Qua cl100k, cùng nội dung tiếng Việt tốn hơn gấp đôi và context chỉ còn chứa khoảng một nửa nội dung.

Tệp 257.669 byte: Lab 4 cho 257.669 / 2,96 ≈ **87.050** token; cl100k\_base ≈ 98.347; o200k\_base ≈ 61.643. Tokenizer 756 mục của bạn thắng cl100k khoảng 11% dù vocab nhỏ hơn 130 lần, vì mọi phép gộp của nó học từ tiếng Việt.

Hai nguyên nhân: (1) chữ có dấu tốn 2–3 byte UTF-8 (Bài 1); (2) dữ liệu train tokenizer chủ yếu là tiếng Anh và code, nên tiếng Việt ít được gộp. Nguyên nhân (2) mới là chính: cùng số byte, tokenizer phù hợp cho ít token hơn hẳn.

```python
vi = "Hà Nội là thủ đô của Việt Nam, nằm bên bờ sông Hồng."
en = "Hanoi is the capital of Vietnam, located on the bank of the Red River."
for s in (vi, en):
    print(len(s), len(s.encode("utf-8")), round(len(s.encode()) / len(s), 3))

tok = {"gpt2": (274, 72), "cl100k_base": (151, 71), "o200k_base": (95, 71)}  # đo thật, mục 9
P = 2.0                                                                    # đô la / 1 triệu token
for name, (v, e) in tok.items():
    r = v / e
    print(f"{name:12s} tỉ lệ {r:.2f}  chi phí {r * P:.2f}  context ~{128 / r:.1f}k")
for name, bpt in [("Lab 4", 2.96), ("cl100k_base", 2.62), ("o200k_base", 4.18)]:
    print(name, round(257669 / bpt))
```

Kết quả (đã chạy):

```
52 72 1.385
70 70 1.0
gpt2         tỉ lệ 3.81  chi phí 7.61  context ~33.6k
cl100k_base  tỉ lệ 2.13  chi phí 4.25  context ~60.2k
o200k_base   tỉ lệ 1.34  chi phí 2.68  context ~95.7k
Lab 4 87050
cl100k_base 98347
o200k_base 61643
```

### Bài 6 (Vừa) — Shape của Q, K, V

Cấu hình Lab 5: B = 8, T = 256, C = 384, n\_head = 6. (a) head\_size bằng bao nhiêu? (b) Ghi shape sau từng bước của `CausalSelfAttention` ở Bài giảng 2, mục 7. (c) Tensor `att` có bao nhiêu số? Ở float32 tốn bao nhiêu MiB cho một lớp? (d) T tăng lên 512 thì `q` và `att` lớn lên bao nhiêu lần?

**Lời giải.**

head\_size = C / n\_head = 384 / 6 = **64**. Đây cũng là d dùng để chia √d (chia 8, không chia √384).

| Bước | Phép tính | Shape |
| --- | --- | --- |
| 1 | Đầu vào x | (8, 256, 384) |
| 2 | `qkv = x @ W_qkv` (W\_qkv: 384 × 1.152) | (8, 256, 1152) |
| 3 | Tách q, k, v | mỗi cái (8, 256, 384) |
| 4 | `view(B, T, 6, 64).transpose(1, 2)` | (8, 6, 256, 64) |
| 5 | `k.transpose(-2, -1)` | (8, 6, 64, 256) |
| 6 | `q @ kᵀ / √64` | (8, 6, 256, 256) |
| 7 | `att @ v` | (8, 6, 256, 64) |
| 8 | `transpose(1, 2).view(B, T, C)` | (8, 256, 384) |

`att` có 8 × 6 × 256 × 256 = **3.145.728** số. Mỗi số float32 4 byte: 12.582.912 byte = **12 MiB** mỗi lớp. `q` chỉ có 786.432 số, ít hơn 4 lần.

T = 512: `q` gấp 2 lần (tuyến tính theo T), `att` gấp 4 lần thành 48 MiB (theo T²). Bài 12 đẩy ý này đến T = 128.000.

```python
import numpy as np

B, T, C, nh = 8, 256, 384, 6
hs = C // nh
x = np.zeros((B, T, C), dtype=np.float32)
qkv = x @ np.zeros((C, 3 * C), dtype=np.float32)
q, k, v = np.split(qkv, 3, axis=2)
q, k, v = (t.reshape(B, T, nh, hs).transpose(0, 2, 1, 3) for t in (q, k, v))
att = q @ k.transpose(0, 1, 3, 2)
y = (att @ v).transpose(0, 2, 1, 3).reshape(B, T, C)
print(qkv.shape, q.shape, att.shape, y.shape)
print(att.size, att.nbytes / 2**20, "MiB")
```

Kết quả (đã chạy, numpy 2.x):

```
(8, 256, 1152) (8, 6, 256, 64) (8, 6, 256, 256) (8, 256, 384)
3145728 12.0 MiB
```

### Bài 7 (Vừa) — Attention tính tay cho 3 token

Làm lại 6 bước của Bài giảng 2, mục 4 với số mới (d = 2):

```latex
X = \begin{pmatrix} 1 & 1 \\ 2 & 0 \\ 0 & 1 \end{pmatrix},\quad W_Q = \begin{pmatrix} 1 & 0 \\ 0 & 1 \end{pmatrix},\quad W_K = \begin{pmatrix} 1 & 1 \\ 0 & 1 \end{pmatrix},\quad W_V = \begin{pmatrix} 0 & 1 \\ 1 & 0 \end{pmatrix}
```

(a) Tính Q, K, V. (b) Tính QKᵀ và chia √2. (c) Áp mask nhân quả rồi softmax từng hàng. (d) Nhân V. Token nào "nhìn" token nào nhiều nhất?

**Lời giải.**

**Bước 1 — chiếu**: W\_Q là ma trận đơn vị nên Q = X: (1, 1), (2, 0), (0, 1). K = X × W\_K: hàng 1 = (1·1 + 1·0, 1·1 + 1·1) = (1, 2); hàng 2 = (2, 2); hàng 3 = (0, 1). W\_V đổi chỗ hai cột: V = (1, 1), (0, 2), (1, 0).

**Bước 2 — điểm QKᵀ** (hàng t, cột s = q\_t · k\_s):

|  | k₁ = (1, 2) | k₂ = (2, 2) | k₃ = (0, 1) |
| --- | --- | --- | --- |
| q₁ = (1, 1) | 3 | 4 | 1 |
| q₂ = (2, 0) | 2 | 4 | 0 |
| q₃ = (0, 1) | 2 | 2 | 1 |

**Bước 3 — chia √2 ≈ 1,4142**: hàng 1 = (2,1213; 2,8284; 0,7071); hàng 2 = (1,4142; 2,8284; 0); hàng 3 = (1,4142; 1,4142; 0,7071).

**Bước 4 — mask**: hàng 1 = (2,1213; −∞; −∞); hàng 2 = (1,4142; 2,8284; −∞); hàng 3 giữ nguyên.

**Bước 5 — softmax từng hàng**:

- Hàng 1: chỉ một ô hữu hạn → (1; 0; 0).
- Hàng 2: trừ 2,8284 → (−1,4142; 0). Mũ: 0,2431 và 1; tổng 1,2431. Trọng số = (0,1956; 0,8044; 0).
- Hàng 3: trừ 1,4142 → (0; 0; −0,7071). Mũ: 1; 1; 0,4931; tổng 2,4931. Trọng số = (0,4011; 0,4011; 0,1978).

**Bước 6 — nhân V**:

- out₁ = 1 × (1, 1) = **(1, 1)**.
- out₂ = 0,1956 × (1, 1) + 0,8044 × (0, 2) = **(0,1956; 1,8044)**.
- out₃ = 0,4011 × (1, 1) + 0,4011 × (0, 2) + 0,1978 × (1, 0) = **(0,5989; 1,2033)**.

Đọc kết quả: điểm lớn nhất của token 1 là với token 2 (4), nhưng mask cấm nhìn tương lai nên nó chỉ nhìn chính mình. Token 2 dành 80% cho token 2 vì k₂ cùng hướng với q₂ nhất. Token 3 chia đều 40% cho token 1 và token 2, vì q₃ = (0, 1) chỉ đọc thành phần thứ hai của key, mà k₁ và k₂ cùng bằng 2 ở đó.

```python
import numpy as np
np.set_printoptions(precision=4, suppress=True)

X  = np.array([[1., 1.], [2., 0.], [0., 1.]])
Wq = np.eye(2)
Wk = np.array([[1., 1.], [0., 1.]])
Wv = np.array([[0., 1.], [1., 0.]])

def softmax(z, axis=-1):
    e = np.exp(z - z.max(axis=axis, keepdims=True))
    return e / e.sum(axis=axis, keepdims=True)

Q, K, V = X @ Wq, X @ Wk, X @ Wv
S = Q @ K.T / np.sqrt(Q.shape[1])                 # bước 2-3
mask = np.tril(np.ones((3, 3), dtype=bool))
A = softmax(np.where(mask, S, -np.inf))           # bước 4-5
print(Q @ K.T, S, A, A @ V, sep="\n")              # bước 6: A @ V
```

Kết quả (đã chạy, numpy 2.x):

```
[[3. 4. 1.]
 [2. 4. 0.]
 [2. 2. 1.]]
[[2.1213 2.8284 0.7071]
 [1.4142 2.8284 0.    ]
 [1.4142 1.4142 0.7071]]
[[1.     0.     0.    ]
 [0.1956 0.8044 0.    ]
 [0.4011 0.4011 0.1978]]
[[1.     1.    ]
 [0.1956 1.8044]
 [0.5989 1.2033]]
```

### Bài 8 (Vừa) — Bốn cách viết attention sai

Dùng ma trận điểm đã chia √2 của Bài 7. Tính ma trận trọng số và tổng mỗi hàng cho từng cách sai, rồi nói vì sao sai: (a) softmax không mask, rồi nhân 0 vào ô tương lai; (b) điền 0 (thay vì −∞) vào ô tương lai trước softmax; (c) mask đúng nhưng softmax theo cột (`axis=0`); (d) quên chia √d.

**Lời giải.**

| Cách | Hàng 1 | Hàng 2 | Hàng 3 | Tổng hàng | Sai ở đâu |
| --- | --- | --- | --- | --- | --- |
| Đúng (Bài 7) | (1; 0; 0) | (0,1956; 0,8044; 0) | (0,4011; 0,4011; 0,1978) | 1; 1; 1 | — |
| (a) nhân 0 sau softmax | (0,3057; 0; 0) | (0,1867; 0,7679; 0) | (0,4011; 0,4011; 0,1978) | 0,3057; 0,9546; 1 | Hàng không cộng bằng 1, đầu ra của token đầu bị thu nhỏ còn 31% |
| (b) điền 0 trước softmax | (0,8066; 0,0967; 0,0967) | (0,1867; 0,7679; 0,0454) | (0,4011; 0,4011; 0,1978) | 1; 1; 1 | Tổng đúng nhưng token 1 vẫn nhìn tương lai 19,3%: rò rỉ đáp án |
| (c) softmax theo cột | (0,5035; 0; 0) | (0,2483; 0,8044; 0) | (0,2483; 0,1956; 1) | 0,5035; 1,0527; 1,4438 | Mỗi cột cộng bằng 1, không phải mỗi hàng |
| (d) quên chia √d | (1; 0; 0) | (0,1192; 0,8808; 0) | (0,4223; 0,4223; 0,1554) | 1; 1; 1 | Nhọn hơn; với d = 2 còn nhẹ, với d = 64 gần one-hot (Bài 9) |

(b) là lỗi nguy hiểm nhất vì không có dấu hiệu nào: tổng hàng vẫn bằng 1. Điểm 0 không có nghĩa là "cấm", nó chỉ là một điểm bình thường, nên e⁰ = 1 vẫn nhận trọng số. Dấu hiệu khi train: loss xuống thấp bất thường nhưng sinh văn bản vô nghĩa, vì lúc sinh không còn tương lai để chép.

Cách kiểm nhanh cho mọi code attention: in `A.sum(axis=-1)` (phải toàn 1) và `A[0]` (phải là (1, 0, 0, …)).

```python
# tiếp code Bài 7
print(softmax(S) * mask)                          # (a)
print(softmax(np.where(mask, S, 0.0)))            # (b)
A_col = softmax(np.where(mask, S, -np.inf), axis=0)
print(A_col, A_col.sum(axis=1))                   # (c)
print(softmax(np.where(mask, Q @ K.T, -np.inf)))  # (d)
```

Kết quả (đã chạy, numpy 2.x):

```
[[0.3057 0.     0.    ]
 [0.1867 0.7679 0.    ]
 [0.4011 0.4011 0.1978]]
[[0.8066 0.0967 0.0967]
 [0.1867 0.7679 0.0454]
 [0.4011 0.4011 0.1978]]
[[0.5035 0.     0.    ]
 [0.2483 0.8044 0.    ]
 [0.2483 0.1956 1.    ]] [0.5035 1.0527 1.4438]
[[1.     0.     0.    ]
 [0.1192 0.8808 0.    ]
 [0.4223 0.4223 0.1554]]
```

### Bài 9 (Khó) — Vì sao chia √d: kiểm bằng mô phỏng

d = 64 (head\_size của GPT-2 small và Lab 5), T = 8 token. Sinh 2.000 hàng điểm q · k với mọi phần tử q, k \~ N(0, 1). (a) Dự đoán độ lệch chuẩn của điểm khi không chia và khi chia √d. (b) Chạy mô phỏng, đo trọng số lớn nhất trung bình mỗi hàng, tỉ lệ hàng gần one-hot (trọng số lớn nhất > 0,99), và độ dốc lớn nhất p(1 − p) của softmax trong hàng. (c) Nếu q, k có độ lệch chuẩn 0,5 thay vì 1 thì chia √d còn đủ không?

**Lời giải.**

Theo công thức mục 6: Var(q · k) = d = 64, nên độ lệch chuẩn = √64 = 8. Chia √d thì phương sai về 1, độ lệch chuẩn 1.

| Đại lượng (T = 8, d = 64) | Không chia | Chia √d |
| --- | --- | --- |
| Độ lệch chuẩn của điểm | 7,972 | 0,997 |
| Trọng số lớn nhất, trung bình | 0,8700 | 0,3552 |
| Tỉ lệ hàng có trọng số lớn nhất > 0,99 | 36,6% | 0% |
| p(1 − p) lớn nhất trong hàng, trung bình (tối đa 0,25) | 0,0845 | 0,2163 |

Không chia: hơn một phần ba số hàng gần one-hot ngay lúc khởi tạo, trước khi model học được gì. Độ dốc của softmax còn khoảng 0,08, nhỏ hơn 2,6 lần so với khi chia. Gradient yếu đi, giống tanh bão hoà ở tuần 8. Chia √d: trọng số lớn nhất khoảng 0,36, nằm giữa "chia đều" (1/8 = 0,125) và one-hot (1), đủ mềm để học.

Độ lệch chuẩn 0,5: mỗi tích q\_i k\_i có phương sai 0,25 × 0,25 = 0,0625, nên sau khi chia √d phương sai là 0,0625 (mô phỏng: 0,0621). Điểm quá nhỏ, attention gần như chia đều như trung bình thô ở mục 2. Chia √d chỉ đúng khi q, k có phương sai quanh 1; LayerNorm trước attention và cách khởi tạo trọng số ở tuần 8 giữ điều kiện đó.

```python
import numpy as np

rng = np.random.default_rng(0)
def softmax(z):
    e = np.exp(z - z.max(axis=-1, keepdims=True))
    return e / e.sum(axis=-1, keepdims=True)

T, d, n = 8, 64, 2000
q = rng.standard_normal((n, 1, d))       # 2.000 query
k = rng.standard_normal((n, T, d))       # mỗi query so với 8 key
s = (q * k).sum(-1)                      # (2000, 8) điểm q·k
for name, z in [("không chia", s), ("chia √d", s / np.sqrt(d))]:
    p = softmax(z)
    pmax = p.max(-1)
    slope = (p * (1 - p)).max(-1)        # ∂p_i/∂z_i = p_i(1 - p_i)
    print(f"{name:10s} std={z.std():.3f}  max TB={pmax.mean():.4f}  "
          f">0,99: {np.mean(pmax > 0.99):.3f}  p(1-p)={slope.mean():.4f}")
s2 = ((0.5 * q) * (0.5 * k)).sum(-1) / np.sqrt(d)
print("std 0,5 -> var sau khi chia √d:", round(s2.var(), 4))
```

Kết quả (đã chạy, numpy 2.x, seed 0):

```
không chia std=7.972  max TB=0.8700  >0,99: 0.366  p(1-p)=0.0845
chia √d    std=0.997  max TB=0.3552  >0,99: 0.000  p(1-p)=0.2163
std 0,5 -> var sau khi chia √d: 0.0621
```

### Bài 10 (Khó) — Đếm tham số multi-head

Lớp `CausalSelfAttention` của Bài giảng 2, mục 7, C = 384. (a) Với n\_head = 6, `bias=False`: W\_qkv và W\_O có bao nhiêu tham số? (b) Đổi n\_head thành 12 hoặc 1 thì sao? (c) Bật bias thì thêm bao nhiêu? (d) Viết rời 6 head, mỗi head có ba `Linear(384, 64)` riêng, cộng W\_O: tổng có khác không? (e) Biến thể GQA: 6 head query nhưng chỉ 2 head key/value (head\_size vẫn 64). Đếm tham số và số giá trị KV cache phải lưu cho mỗi token, mỗi lớp. (f) GPT-2 small (C = 768, 12 head, có bias, 12 lớp): phần attention chiếm bao nhiêu phần trăm 124,4 M tham số?

**Lời giải.**

W\_qkv: 384 × 1.152 = 442.368. W\_O: 384 × 384 = 147.456. Tổng **589.824 = 4C²**.

n\_head chỉ quyết định cách `view` cắt C chiều thành nhóm, không tạo thêm ma trận. n\_head = 12 (head\_size 32) hay 1 (head\_size 384) đều là 589.824. Thứ thay đổi là số phân bố trọng số và d dùng để chia √d.

Bias: 3 × 384 cho q, k, v cộng 384 cho W\_O = 1.536. Tổng 591.360.

Viết rời: 6 head × 3 × (384 × 64) = 442.368, cộng W\_O 147.456 = 589.824. Giống hệt: W\_qkv chỉ là 18 ma trận 384 × 64 xếp cạnh nhau để nhân một lần cho nhanh.

GQA: W\_Q 384 × 384 = 147.456; W\_K và W\_V mỗi cái 384 × (2 × 64) = 49.152; W\_O 147.456. Tổng **393.216**, ít hơn 33%. KV cache mỗi token mỗi lớp: đầy đủ 2 × 6 × 64 = 768 giá trị; GQA 2 × 2 × 64 = 256, nhỏ hơn 3 lần. Lợi lớn của GQA là bộ nhớ lúc sinh, không phải số tham số.

GPT-2 small: mỗi lớp 4 × 768² + 4 × 768 = 2.362.368; 12 lớp = 28.348.416, tức **22,8%** model. Phần còn lại chủ yếu là MLP và embedding (Bài 4).

```python
def attn_params(C, n_head, n_kv=None, bias=False):
    n_kv = n_kv or n_head
    hs = C // n_head
    q = C * C + (C if bias else 0)                          # W_Q
    kv = 2 * (C * n_kv * hs + (n_kv * hs if bias else 0))   # W_K, W_V
    o = C * C + (C if bias else 0)                          # W_O
    return q + kv + o

for args in [(384, 6), (384, 12), (384, 1), (384, 6, None, True), (384, 6, 2)]:
    print(args, f"{attn_params(*args):,}")
print("KV cache/token/lớp:", 2 * 6 * 64, "vs", 2 * 2 * 64)
g = attn_params(768, 12, None, True)
print(f"GPT-2: {g:,} x 12 = {12 * g:,} ({12 * g / 124_439_808:.1%})")
```

Kết quả (đã chạy):

```
(384, 6) 589,824
(384, 12) 589,824
(384, 1) 589,824
(384, 6, None, True) 591,360
(384, 6, 2) 393,216
KV cache/token/lớp: 768 vs 256
GPT-2: 2,362,368 x 12 = 28,348,416 (22.8%)
```

### Bài 11 (Khó) — BPE có regex: đếm cặp theo khúc kèm tần suất

Trong Lab 4, train với regex nhanh hơn nhiều nếu đếm mỗi khúc duy nhất một lần, nhân với số lần nó xuất hiện. Chuỗi `nhanh nhà nhanh nhanh`. (a) Cắt bằng pattern GPT-2 ở mục 6. (b) Ghi mỗi khúc duy nhất kèm tần suất. (c) Đếm cặp byte có trọng số, so với đếm trên cả chuỗi không regex. Cặp nào biến mất? (d) Vì sao cách này nhanh hơn trên tệp 258 KB?

**Lời giải.**

Pattern GPT-2 cho 4 khúc: `'nhanh'`, `' nhà'`, `' nhanh'`, `' nhanh'`. Dấu cách dính đầu khúc, nên `nhanh` đầu câu và `  nhanh ` là hai khúc khác nhau.

| Khúc | Tần suất | Byte |
| --- | --- | --- |
| `nhanh` | 1 | 110 104 97 110 104 |
| `  nhà ` | 1 | 32 110 104 195 160 |
| `  nhanh ` | 2 | 32 110 104 97 110 104 |

Đếm cặp trong từng khúc, nhân với tần suất:

| Cặp | Có regex | Không regex |
| --- | --- | --- |
| (110, 104) `nh` | 2 + 1 + 2 × 2 = 7 | 7 |
| (104, 97) `ha` | 1 + 2 = 3 | 3 |
| (97, 110) `an` | 3 | 3 |
| (32, 110) `  n ` | 1 + 2 = 3 | 3 |
| (104, 195) | 1 | 1 |
| (195, 160) = byte của `à` | 1 | 1 |
| (104, 32) ` h  ` | — | 2 |
| (160, 32) cuối `à` + dấu cách | — | 1 |
| Tổng | 18 | 21 |

Hai cặp vắt qua dấu cách biến mất (3 lần đếm). Vì vậy tokenizer có regex không bao giờ tạo token kiểu `'người d'` như bảng 500 lượt ở mục 4. Trong khi đó cặp (195, 160) nằm trọn trong một chữ vẫn được đếm: BPE vẫn ghép nửa ký tự như bình thường.

Nhanh hơn vì văn bản thật lặp rất nhiều: `  được `, `  của `, `  là ` xuất hiện hàng nghìn lần nhưng chỉ cần đếm và gộp một lần mỗi lượt. Mỗi lượt gộp chạy trên vài nghìn khúc duy nhất thay vì 257.669 byte.

```python
import regex as re
from collections import Counter

GPT2 = r"""'(?:[sdmt]|ll|ve|re)| ?\p{L}+| ?\p{N}+| ?[^\s\p{L}\p{N}]+|\s+(?!\S)|\s+"""
text = "nhanh nhà nhanh nhanh"
freq = Counter(re.findall(GPT2, text))        # khúc duy nhất -> số lần gặp
print(dict(freq))
pairs = Counter()
for chunk, f in freq.items():
    b = list(chunk.encode("utf-8"))
    for p in zip(b, b[1:]):
        pairs[p] += f                             # cộng theo tần suất của khúc
b = list(text.encode("utf-8"))
raw = Counter(zip(b, b[1:]))
print("có regex:   ", pairs.most_common(), sum(pairs.values()))
print("không regex:", raw.most_common(), sum(raw.values()))
```

Kết quả (đã chạy):

```
{'nhanh': 1, ' nhà': 1, ' nhanh': 2}
có regex:    [((110, 104), 7), ((104, 97), 3), ((97, 110), 3), ((32, 110), 3), ((104, 195), 1), ((195, 160), 1)] 18
không regex: [((110, 104), 7), ((104, 97), 3), ((97, 110), 3), ((32, 110), 3), ((104, 32), 2), ((104, 195), 1), ((195, 160), 1), ((160, 32), 1)] 21
```

### Bài 12 (Khó) — Chi phí T² của attention

Một lớp attention của GPT-2 small: C = 768, 12 head. Đếm mỗi phép nhân-cộng là 2 FLOP. Phần chiếu (W\_qkv và W\_O, tổng 4C² trọng số) tốn 8TC² FLOP. Phần QKᵀ và A × V, cộng qua mọi head, mỗi phần tốn 2T²C. (a) Viết tỉ lệ hai phần và tìm T hoà vốn. (b) Lập bảng cho T = 1.024; 1.536; 8.192; 128.000, kèm bộ nhớ để lưu ma trận attention fp16 (2 byte/ô) cho một chuỗi, một lớp. (c) Tính cả MLP (8C² trọng số, tức 16TC² FLOP), T từ bao nhiêu thì phần T² lớn hơn cả khối còn lại? (d) Một tài liệu tiếng Việt có 100.000 token qua o200k\_base. Qua cl100k\_base nó dài bao nhiêu token (dùng tỉ lệ 151 / 95 ở mục 9)? Phần T² đắt hơn bao nhiêu lần?

**Lời giải.**

Tỉ lệ = 4T²C / 8TC² = T / 2C. Hoà vốn khi T = 2C = **1.536**. Dưới mốc này, phần chiếu (tỉ lệ theo T) đắt hơn; trên mốc này, phần T² lấn át.

| T | Chiếu (FLOP) | QKᵀ + A × V (FLOP) | Tỉ lệ | Ma trận attention fp16 |
| --- | --- | --- | --- | --- |
| 1.024 | 4,83 × 10⁹ | 3,22 × 10⁹ | 0,67 | 25 MB |
| 1.536 | 7,25 × 10⁹ | 7,25 × 10⁹ | 1,00 | 57 MB |
| 8.192 | 3,87 × 10¹⁰ | 2,06 × 10¹¹ | 5,33 | 1,61 GB |
| 128.000 | 6,04 × 10¹¹ | 5,03 × 10¹³ | 83,3 | 393 GB |

Bộ nhớ = 12 head × T² × 2 byte. Ở T = 128.000, riêng một lớp của một chuỗi đã cần 393 GB, vượt xa mọi GPU. FlashAttention tính theo từng khối nhỏ và không bao giờ lưu cả ma trận, nên bộ nhớ chỉ còn tuyến tính theo T. Nhưng số FLOP vẫn theo T² (mask nhân quả cho bỏ qua khoảng một nửa số khối).

Tính cả MLP: phần theo T là 8TC² + 16TC² = 24TC². 4T²C > 24TC² khi T > 6C = **4.608**.

Tokenizer: 100.000 × 151 / 95 ≈ **158.947** token qua cl100k\_base, dài hơn 1,59 lần. Phần theo T đắt hơn 1,59 lần, phần T² đắt hơn 1,59² ≈ **2,53 lần**. Một tokenizer tốt cho tiếng Việt tiết kiệm cả tiền API (Bài 5) lẫn phép tính bên trong model.

```python
C, nh = 768, 12
for T in [1024, 1536, 8192, 128_000]:
    proj = 8 * T * C * C          # W_qkv + W_O
    attn = 4 * T * T * C          # QKᵀ và A @ V
    mem = nh * T * T * 2          # ma trận attention fp16, 1 chuỗi, 1 lớp
    print(f"T={T:7d} chiếu={proj:.2e} attention={attn:.2e} "
          f"tỉ lệ={attn / proj:.2f} bộ nhớ={mem / 1e9:.3f} GB")
r = 151 / 95
print(round(100_000 * r), round(r, 2), round(r**2, 2))
```

Kết quả (đã chạy):

```
T=   1024 chiếu=4.83e+09 attention=3.22e+09 tỉ lệ=0.67 bộ nhớ=0.025 GB
T=   1536 chiếu=7.25e+09 attention=7.25e+09 tỉ lệ=1.00 bộ nhớ=0.057 GB
T=   8192 chiếu=3.87e+10 attention=2.06e+11 tỉ lệ=5.33 bộ nhớ=1.611 GB
T= 128000 chiếu=6.04e+11 attention=5.03e+13 tỉ lệ=83.33 bộ nhớ=393.216 GB
158947 1.59 2.53
```

### Bài 13 (Vừa) — BPE cấp byte trên "đi đâu đó đây"

Chuỗi "đi đâu đó đây" ở dạng NFC. Byte cần biết: đ = C4 91 (196, 145); â = C3 A2 (195, 162); ó = C3 B3 (195, 179); i = 105; u = 117; y = 121; dấu cách = 32. (a) Viết dãy byte ban đầu; dài bao nhiêu? (b) Chạy tay 3 lượt BPE (hoà thì lấy cặp gặp trước), ghi cặp gộp, số đếm và dãy sau mỗi lượt. (c) Token 258 gồm những byte nào? Decode riêng nó ra gì, vì sao? (d) Với merges vừa học, encode " đây" ra gì? Decode `[196, 145, 105]` rồi encode lại có ra đúng `[196, 145, 105]` không?

**Lời giải.**

(a) 20 byte, dù chỉ có 13 ký tự: `196 145 105 32 196 145 195 162 117 32 196 145 195 179 32 196 145 195 162 121`. Bốn chữ "đ" và ba chữ có dấu, mỗi chữ 2 byte.

(b) Mỗi lượt đếm lại trên dãy mới:

| Lượt | Số đếm lớn nhất | Gộp | Byte của token mới | Độ dài sau gộp |
| --- | --- | --- | --- | --- |
| 1 | (196, 145) = 4; (32, 196) = 3; (145, 195) = 3 | (196, 145) → 256 | C4 91 = "đ" trọn vẹn | 16 |
| 2 | (32, 256) = 3; (256, 195) = 3 (hoà, (32, 256) gặp trước) | (32, 256) → 257 | 20 C4 91 = " đ" | 13 |
| 3 | (257, 195) = 3; (195, 162) = 2 | (257, 195) → 258 | 20 C4 91 C3 | 10 |

Dãy cuối: `256 105 258 162 117 258 179 258 162 121`. Nén 20 / 10 = 2 lần.

(c) Token 258 = 20 C4 91 C3: " đ" cộng byte đầu C3 của "â" hoặc "ó". Byte C3 báo trước một ký tự 2 byte nhưng byte thứ hai nằm ở token sau, nên decode riêng ra `' đ�'`. Nối cả dãy rồi mới decode thì ra đúng câu gốc. Đây là cùng hiện tượng E1 BB ở mục 4, nhưng trên chữ 2 byte.

(d) " đây" = 32 196 145 195 162 121. Encode theo id merge nhỏ nhất: (196, 145) → 256, rồi (32, 256) → 257, rồi (257, 195) → 258. Kết quả `[258, 162, 121]`, 3 token. Decode `[196, 145, 105]` ra "đi", nhưng encode "đi" ra `[256, 105]`: cùng văn bản, khác dãy id. Vậy `decode(encode(x)) == x` luôn đúng (với x đã NFC), còn `encode(decode(ids)) == ids` thì không. Khi kiểm tokenizer, chỉ test chiều thứ nhất.

```python
import unicodedata

def get_stats(ids):
    counts = {}
    for pair in zip(ids, ids[1:]):
        counts[pair] = counts.get(pair, 0) + 1
    return counts

def merge(ids, pair, idx):
    out, i = [], 0
    while i < len(ids):
        if i < len(ids) - 1 and (ids[i], ids[i + 1]) == pair:
            out.append(idx); i += 2
        else:
            out.append(ids[i]); i += 1
    return out

text = unicodedata.normalize("NFC", "đi đâu đó đây")
ids = list(text.encode("utf-8"))
print("ban đầu:", ids, "| độ dài", len(ids))
merges, vocab = {}, {i: bytes([i]) for i in range(256)}
for step in range(3):
    stats = get_stats(ids)
    pair = max(stats, key=stats.get)
    idx = 256 + step
    ids = merge(ids, pair, idx)
    merges[pair] = idx
    vocab[idx] = vocab[pair[0]] + vocab[pair[1]]
    print(f"lượt {step + 1}: gộp {pair} (đếm {stats[pair]}) -> {idx} = {vocab[idx]!r}:", ids, "| độ dài", len(ids))

print("token 258 decode riêng:", repr(vocab[258].decode("utf-8", errors="replace")))
print("cả dãy decode:", repr(b"".join(vocab[i] for i in ids).decode("utf-8")))

def encode(s):
    ids = list(unicodedata.normalize("NFC", s).encode("utf-8"))
    while len(ids) >= 2:
        stats = get_stats(ids)
        pair = min(stats, key=lambda p: merges.get(p, float("inf")))
        if pair not in merges:
            break
        ids = merge(ids, pair, merges[pair])
    return ids

def decode(ids):
    return b"".join(vocab[i] for i in ids).decode("utf-8", errors="replace")

print("encode('đi đâu đó đây') == dãy train:", encode("đi đâu đó đây") == ids)
print("encode(' đây'):", encode(" đây"))
x = [196, 145, 105]
print("decode", x, "=", repr(decode(x)), "-> encode lại:", encode(decode(x)))
```

Kết quả (đã chạy, Python 3.13):

```
ban đầu: [196, 145, 105, 32, 196, 145, 195, 162, 117, 32, 196, 145, 195, 179, 32, 196, 145, 195, 162, 121] | độ dài 20
lượt 1: gộp (196, 145) (đếm 4) -> 256 = b'\xc4\x91': [256, 105, 32, 256, 195, 162, 117, 32, 256, 195, 179, 32, 256, 195, 162, 121] | độ dài 16
lượt 2: gộp (32, 256) (đếm 3) -> 257 = b' \xc4\x91': [256, 105, 257, 195, 162, 117, 257, 195, 179, 257, 195, 162, 121] | độ dài 13
lượt 3: gộp (257, 195) (đếm 3) -> 258 = b' \xc4\x91\xc3': [256, 105, 258, 162, 117, 258, 179, 258, 162, 121] | độ dài 10
token 258 decode riêng: ' đ�'
cả dãy decode: 'đi đâu đó đây'
encode('đi đâu đó đây') == dãy train: True
encode(' đây'): [258, 162, 121]
decode [196, 145, 105] = 'đi' -> encode lại: [256, 105]
```

### Lỗi thường gặp

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| Hai chuỗi "Việt" trông giống hệt nhau nhưng `==` ra `False`, hoặc cùng một chữ ra hai dãy token khác nhau | Dữ liệu lẫn NFC và NFD | `unicodedata.normalize("NFC", text)` trước khi train và trước khi encode (Bài 1) |
| `UnicodeDecodeError`, hoặc chữ Việt thành `�` khi in từng token | Decode từng token rời; một token có thể chỉ là nửa ký tự UTF-8 | Nối bytes của cả dãy rồi mới `.decode("utf-8", errors="replace")` (Bài 3) |
| Encode ra dãy khác với tiktoken hoặc khác lúc train | Khi encode lại chọn cặp theo số đếm, hoặc tìm đoạn khớp dài nhất | Chọn cặp có id merge nhỏ nhất: `min(stats, key=lambda p: merges.get(p, inf))` (Bài 3) |
| Đếm đúng nhưng dãy sau khi gộp dài sai, `aaa` thành `97 256` | `merge` không nhảy 2 bước sau khi gộp, hoặc quét từ phải sang | Quét trái sang phải, `i += 2` sau mỗi lần gộp (Bài 2) |
| Vocab có token như `'h '`, `'người d'`, `'dog.'` | Không cắt khúc bằng regex trước BPE | Cắt bằng pattern GPT-4 rồi đếm cặp trong từng khúc (Bài 11) |
| `IndexError: index out of range in self` ở embedding sau khi thêm special token | Bảng embedding và lớp output vẫn có V hàng cũ | V mới = 256 + số merge + số special; tạo lại `nn.Embedding` và `lm_head` (Bài 4) |
| `RuntimeError: shape '[8, 256, 6, 64]' is invalid`, hoặc `view` báo tensor không liên tục khi ghép head | `view` trước khi tách q, k, v; hoặc quên `transpose(1, 2)` / `.contiguous()` trước `view(B, T, C)` | Đi đúng thứ tự bảng shape Bài 6; ghép bằng `.transpose(1, 2).contiguous().view(B, T, C)` |
| Loss train tụt rất nhanh về gần 0 nhưng sinh văn bản vô nghĩa | Thiếu mask, hoặc điền 0 thay vì −∞: token nhìn thấy tương lai (Bài 8b) | `masked_fill(~mask, float("-inf"))` trước softmax; kiểm `att[0, 0, 0]` = (1, 0, …, 0) |
| Tổng mỗi hàng attention khác 1 | Nhân mask sau softmax, hoặc softmax sai chiều (Bài 8a, 8c) | Softmax `dim=-1` sau khi đặt −∞; in `att.sum(-1)` phải toàn 1 |
| `nan` trong attention ngay bước đầu | Mask bỏ cả đường chéo (`tril(..., diagonal=-1)`), hàng đầu toàn −∞, softmax thành 0/0 | Dùng `torch.tril(torch.ones(T, T))` có đường chéo: token luôn được nhìn chính nó |
| Attention gần one-hot ngay khi khởi tạo, loss giảm chậm | Quên chia √d, hoặc chia √C thay vì √(head\_size) | Chia `hs**0.5` (√64 = 8 với C = 384, 6 head), không phải √384 (Bài 9) |
| Hết bộ nhớ GPU khi tăng `block_size` từ 256 lên 1.024, dù model nhỏ | Tensor `att` (B, nh, T, T) tăng theo T²: gấp 4 thì tốn gấp 16 | Giảm B, hoặc dùng `F.scaled_dot_product_attention` để không lưu cả ma trận (Bài 6, Bài 12) |
| `UnicodeDecodeError` ngay dòng đọc file dữ liệu (hay gặp trên Windows) | Mở file không ghi `encoding=`, Python dùng bảng mã mặc định của hệ điều hành | Luôn `open(..., encoding="utf-8")` khi đọc và ghi |
| `re.PatternError: bad escape \p at position 0` | Dùng module `re` chuẩn, không hiểu `\p{L}` | `pip install regex`, rồi `import regex as re` (Bài giảng 1 mục 6) |
| `ValueError: max() iterable argument is empty` khi train (Python cũ ghi `max() arg is an empty sequence`) | Dãy còn dưới 2 phần tử, `get_stats` trả dict rỗng | Thêm `if not stats: break` trước `max` |
| Train chạy êm nhưng decode ra ký tự lạ | Id merge đầu tiên đánh từ 255 hoặc từ `len(merges)`, đè lên id của byte | `idx = 256 + k` với k = 0, 1, 2… (Bài 2, Bài 13) |
| `<\|endoftext\|>` trong tokenizer của mình thành nhiều token thường | Đưa cả chuỗi vào regex + BPE | Tách theo special token trước (`re.split` với pattern đã `re.escape`), phần special tra thẳng id (Bài giảng 1 mục 7) |
| Không báo lỗi, shape đúng, nhưng model học kém hẳn | `q.view(B, nh, T, hs)` thẳng từ (B, T, C): mỗi "head" nhận số của nhiều token trộn lẫn | `view(B, T, nh, hs)` rồi mới `transpose(1, 2)` (Bài 6) |

## Câu hỏi tự kiểm tra

Mười ba câu, từ dễ đến khó. Trả lời bằng lời trước, rồi mới xem đáp án mẫu. Người hướng dẫn dùng đáp án mẫu để chấm: đạt khi ý chính đúng, không cần trùng chữ. Mọi con số đã kiểm lại bằng Python và NumPy. Câu 1–7 dùng Bài giảng 1, Câu 8–12 dùng Bài giảng 2, Câu 13 quay lại Bài giảng 1 (mục 5 và 9) với tokenizer của Gemini và Claude.

### Câu 1. Chữ "Đường" (dạng NFC) có bao nhiêu code point và bao nhiêu byte UTF-8? Mã hoá tay chữ "đ" (U+0111).

**Đáp án mẫu.** NFC có 5 code point: Đ (U+0110), ư (U+01B0), ờ (U+1EDD), n, g. Đ và ư nằm trong U+0080–U+07FF nên mỗi chữ 2 byte; ờ trong U+0800–U+FFFF nên 3 byte; n, g mỗi chữ 1 byte. Tổng 2 + 2 + 3 + 1 + 1 = 9 byte. Mã hoá "đ": 0x111 viết 11 bit là 00100 010001; gắn tiền tố thành 110 00100 = 0xC4 = 196 và 10 010001 = 0x91 = 145, tức 2 byte \[196, 145\].

### Câu 2. "tiếng Việt" có len bằng bao nhiêu ở dạng NFC và NFD? Mỗi dạng tốn bao nhiêu byte? Vì sao pipeline phải chuẩn hoá trước khi tokenize?

**Đáp án mẫu.** NFC: 10 code point, 14 byte (ế và ệ mỗi chữ 3 byte). NFD: 14 code point, 18 byte, vì ế thành e + dấu mũ U+0302 + dấu sắc U+0301, ệ thành e + U+0323 + U+0302, mỗi dấu rời 2 byte. Hai chuỗi trông giống hệt nhau nhưng `==` trả về False, nên tokenizer cho hai dãy token khác nhau. Model phải học cùng một chữ hai lần, và bản NFD còn tốn token hơn (mục 3: "Việt Nam" 4 token NFC, 8 token NFD trên cl100k\_base). Vì vậy bước đầu luôn là `unicodedata.normalize("NFC", text)`.

### Câu 3. Train BPE 2 lượt trên chuỗi `abababcab` (a = 97, b = 98, c = 99). Ghi rõ cặp gộp, số đếm và dãy sau mỗi lượt.

**Đáp án mẫu.** Ban đầu 9 token: 97 98 97 98 97 98 99 97 98. Đếm cặp: (97,98) = 4, (98,97) = 2, (98,99) = 1, (99,97) = 1. Lượt 1 gộp (97,98) → 256, dãy thành 256 256 256 99 256 (5 token). Đếm lại: (256,256) = 2 vì "256 256 256" chứa hai cặp chồng nhau. Lượt 2 gộp (256,256) → 257, quét trái sang phải nên dãy thành 257 256 99 256 (4 token). Sau 2 lượt vocab có 258 mục, token 257 = "abab", dãy nén từ 9 còn 4.

### Câu 4. Dùng merges của mục 4: (97,97) → 256, (256,97) → 257, (257,98) → 258. Encode "aaab" và "aaaab" ra bao nhiêu token? Vì sao khác nhau?

**Đáp án mẫu.** "aaab" = 97 97 97 98. Cặp có id merge nhỏ nhất là (97,97) → 256 97 98; rồi (256,97) → 257 98; rồi (257,98) → 258: 1 token. "aaaab" = 97 97 97 97 98. Gộp (97,97) từ trái sang phải được 256 256 98; các cặp (256,256) và (256,98) không có trong merges nên dừng ở 3 token. Thêm một chữ "a" làm số token tăng từ 1 lên 3, vì encode tái hiện thứ tự merge lúc train chứ không tìm cách cắt ngắn nhất. Đây cũng là lý do một từ hiếm hoặc gõ sai bị cắt vụn.

### Câu 5. Vì sao byte-level BPE không bao giờ trả `<UNK>`? Decode riêng token có bytes E1 BB thì ra gì, và phải xử lý thế nào?

**Đáp án mẫu.** Vocab luôn chứa đủ 256 byte (id 0–255), mà mọi chuỗi UTF-8 đều là dãy byte, nên chuỗi lạ nhất cũng rã được về byte. E1 BB là 2 byte đầu của "ệ" (E1 BB 87); đứng riêng nó không phải UTF-8 hợp lệ. `b"\xe1\xbb".decode()` báo lỗi "unexpected end of data", còn `errors="replace"` cho 1 ký tự "�". Vì vậy decode phải nối bytes của cả dãy rồi mới giải mã; nối thêm byte 87 thì ra đúng "ệ". GPT-2 mã hoá "Việt Nam" thành 6 token, trong đó 3 token là 3 byte rời của "ệ".

### Câu 6. Một bộ tài liệu tiếng Anh tốn 300.000 token input. Bản dịch tiếng Việt tốn bao nhiêu token và bao nhiêu tiền qua cl100k\_base và o200k\_base? Giá giả định 2,5 đô la cho 1 triệu token, tỉ lệ VI/EN lấy ở mục 9.

**Đáp án mẫu.** Tiếng Anh: 0,3 × 2,5 = 0,75 đô la. cl100k\_base (2,13 lần): 300.000 × 2,13 = 639.000 token, tức 0,639 × 2,5 ≈ 1,60 đô la. o200k\_base (1,34 lần): 402.000 token, khoảng 1,01 đô la. Context 128k token chứa được nội dung tiếng Việt cỡ 128 / 2,13 ≈ 60k token tiếng Anh với cl100k, 128 / 1,34 ≈ 95,5k với o200k. Gốc của khoản chênh là hai nguyên nhân cộng lại: chữ có dấu tốn 2–3 byte, và vocab học từ dữ liệu chủ yếu tiếng Anh nên có ít merge cho tiếng Việt.

### Câu 7. Special token là gì? Vì sao tiktoken mặc định báo lỗi khi văn bản người dùng chứa `<|endoftext|>`? Thêm 5 special token vào model V = 50.257, C = 768 thì tốn thêm bao nhiêu tham số?

**Đáp án mẫu.** Special token là id dành riêng, không sinh từ BPE, mang tín hiệu điều khiển như "hết tài liệu" hay "lượt của user". Trong cl100k\_base, `<|endoftext|>` là 1 id (100257); coi như chữ thường thì thành 7 token. tiktoken báo lỗi vì nếu âm thầm nhận id 100257 từ văn bản người dùng, họ có thể chèn ranh giới giả để đánh lừa model (prompt injection). Mỗi token mới cần 1 hàng embedding 768 số: 5 × 768 = 3.840 tham số. Nếu lớp output không dùng chung trọng số thì thêm 3.840 nữa, tổng 7.680.

### Câu 8. Token cuối có q = (1, 2); ba token có k₁ = (1, 0), k₂ = (0, 1), k₃ = (1, 1) và v₁ = (1, 0), v₂ = (0, 1), v₃ = (2, 2); d = 2. Tính trọng số attention và đầu ra.

**Đáp án mẫu.** Điểm q · k = (1, 2, 3). Chia √2 ≈ 1,4142: (0,7071; 1,4142; 2,1213). Token cuối được nhìn cả ba token nên mask không xoá ô nào. Softmax: trọng số ≈ (0,140; 0,284; 0,576). Đầu ra = 0,140 × (1, 0) + 0,284 × (0, 1) + 0,576 × (2, 2) ≈ (1,292; 1,436). Token 3 nhận nhiều nhất vì k₃ = (1, 1) cùng hướng nhất với q = (1, 2), và đầu ra kéo về phía v₃.

### Câu 9. head\_size d = 16, các thành phần q, k có trung bình 0, phương sai 1. Độ lệch chuẩn của q · k là bao nhiêu? Với điểm gốc (1, 2, 3), softmax đổi ra sao nếu quên chia √d?

**Đáp án mẫu.** Phương sai của tổng 16 tích là 16, nên độ lệch chuẩn là √16 = 4. Chia √16 = 4 kéo nó về 1. Có chia: softmax(1, 2, 3) = (0,090; 0,245; 0,665), các token khác vẫn được nhìn. Quên chia: điểm phóng 4 lần thành (4, 8, 12), softmax ≈ (0,0003; 0,018; 0,982), gần one-hot. Gradient qua softmax bão hoà về gần 0 nên model học chậm, giống tanh bão hoà ở tuần 8.

### Câu 10. Với T = 4, mask nhân quả chặn bao nhiêu ô? Với T = 1024 thì sao? Hàng 2 có điểm (0,5; 1,5; 3,0): so mask −∞ trước softmax với nhân 0 sau softmax.

**Đáp án mẫu.** Mask chặn các ô s > t: T(T − 1)/2 ô. T = 4: 6 trên 16 ô; T = 1024: 523.776 trên 1.048.576 ô, gần đúng một nửa. Hàng 2 chỉ được nhìn token 1, 2. Mask đúng: đặt ô 3 = −∞ rồi softmax (0,5; 1,5) = (0,269; 0,731; 0), tổng 1. Sai: softmax cả hàng = (0,063; 0,171; 0,766), xoá ô 3 còn (0,063; 0,171), tổng chỉ 0,234 và tỉ trọng còn bị token tương lai chi phối.

### Câu 11. GPT-2 small có C = 768, 12 head. head\_size bằng bao nhiêu? Đếm tham số W\_qkv và W\_O (bỏ bias), so với 1 head rộng 768. Ma trận attention một lớp chiếm bao nhiêu bộ nhớ với T = 1024, B = 1, fp16?

**Đáp án mẫu.** head\_size = 768 / 12 = 64, nên chia √64 = 8. W\_qkv: 768 × 2.304 = 1.769.472; W\_O: 768 × 768 = 589.824; tổng 2.359.296 = 4 × 768². Một head rộng 768 có đúng số tham số này: chia head không tốn thêm tham số, chỉ tách thành 12 phân bố chú ý độc lập. Ma trận attention có 12 × 1024² = 12.582.912 ô, mỗi ô 2 byte fp16, tức 24 MiB cho một lớp. Con số tăng theo T², nên context dài cần FlashAttention để không lưu toàn bộ ma trận.

### Câu 12. Attention và MLP trong một khối khác nhau chỗ nào? Đếm tham số mỗi phần trong một khối GPT-2 small (C = 768, có bias).

**Đáp án mẫu.** Attention là chỗ duy nhất token trao đổi thông tin với nhau: đầu ra của token t trộn value của các token s ≤ t, với trọng số tính lại từ nội dung mỗi câu. MLP xử lý từng token riêng, cùng một bộ trọng số cho mọi vị trí, không nhìn token khác. Attention: 4 × 768² + 4 × 768 = 2.362.368 tham số. MLP (768 → 3.072 → 768): 2 × 768 × 3.072 + 3.072 + 768 = 4.722.432, gấp khoảng 2 lần attention. Nói gọn: attention cho token "nói chuyện", MLP cho token "suy nghĩ" về những gì vừa nghe.

### Câu 13. Tokenizer của Gemini và Claude đã được công bố những gì? Muốn biết một đoạn tiếng Việt tốn bao nhiêu token Claude thì làm sao, và có dùng tiktoken để ước được không?

**Đáp án mẫu.** Google công bố trong [báo cáo kỹ thuật Gemma 3](https://arxiv.org/abs/2503.19786): Gemma 3 dùng chung tokenizer với Gemini 2.0, là tokenizer SentencePiece có tách chữ số, giữ nguyên khoảng trắng và mã hoá cấp byte, vocab khoảng 262k mục. Nghĩa là cùng họ subword như tiktoken và cũng không ra `<UNK>` nhờ có byte dự phòng, nhưng train bằng thư viện khác và vocab lớn hơn o200k. Anthropic không công bố chi tiết tokenizer của Claude (thuật toán, vocab, bảng merges). Điều duy nhất [tài liệu đếm token](https://platform.claude.com/docs/build-with-claude/token-counting) nêu: từ Claude Opus 4.7 trở đi dùng tokenizer mới, cùng văn bản ra khoảng 30% nhiều token hơn các model trước (tuỳ nội dung). Vì vậy không dùng tiktoken để ước token Claude. Hãy gọi endpoint `messages.count_tokens` với đúng model sẽ dùng (miễn phí, có giới hạn số request mỗi phút, kết quả là ước lượng có thể lệch chút ít), hoặc đọc `usage.input_tokens` trong phản hồi, và đếm lại khi đổi model. Tỉ lệ token Việt/Anh của Claude hay Gemini phải tự đo bằng cách đó, không suy ra từ bảng mục 9.

### Nguồn đọc thêm

- [Karpathy, Let's build the GPT Tokenizer](https://www.youtube.com/watch?v=zduSFxRajkE): video dựng BPE byte-level từ đầu, regex GPT-4, special token, và so với tiktoken (Bài giảng 1 mục 3–8, Câu 3–5, 7).
- [Sennrich, Haddow và Birch, Neural Machine Translation of Rare Words with Subword Units](https://arxiv.org/abs/1508.07909): bài báo đưa BPE vào xử lý ngôn ngữ, arXiv 1508.07909 (2015); đọc mục 3.2 về thuật toán gộp cặp (Câu 3–4).
- [3Blue1Brown, Attention in transformers, step-by-step](https://www.3blue1brown.com/lessons/attention): chương 6 của loạt Deep Learning, hình ảnh hoá Q, K, V, mask và multi-head (Bài giảng 2, Câu 8–11).
- [Vaswani và cộng sự, Attention Is All You Need](https://arxiv.org/abs/1706.03762): bài báo gốc Transformer, arXiv 1706.03762 (2017); đọc mục 3.2 về scaled dot-product attention, lý do chia √d\_k và multi-head (Câu 8–11).
- [karpathy/minbpe](https://github.com/karpathy/minbpe): code BPE cấp byte tối giản, giấy phép MIT, viết trong video tokenizer ở trên. Gồm `BasicTokenizer` (BPE thẳng trên văn bản), `RegexTokenizer` (regex tách trước + special token), `GPT4Tokenizer` (tái hiện cl100k\_base của tiktoken) và `exercise.md` là lộ trình tự viết từng bước (Lab 4, Bài 2–3, 11, 13).
- [openai/tiktoken](https://github.com/openai/tiktoken): tokenizer BPE nhanh dùng cho model OpenAI, cài bằng `pip install tiktoken`; `tiktoken.get_encoding("o200k_base")` lấy theo tên, `tiktoken.encoding_for_model("gpt-4o")` lấy theo model. Submodule `tiktoken._educational` có code train BPE nhỏ và hiển thị cách cắt, dễ đọc hơn bản chính (Bài giảng 1 mục 6–9, Bài 5).
