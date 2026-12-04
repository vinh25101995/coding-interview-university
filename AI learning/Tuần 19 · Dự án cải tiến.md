# Tuần 19 — Dự án: cải tiến

## Vòng lặp cải tiến: phân tích lỗi, giả thuyết, ablation

Tuần 19 có 2–3 vòng cải tiến. Mỗi vòng chỉ thay **một** thứ, chọn thứ đó từ loại lỗi gặp nhiều nhất, và kết luận bằng số đo trên cùng bộ đánh giá đã chốt ở tuần 18. Làm đúng vòng lặp này quan trọng hơn đạt điểm cao: tiêu chí "Đo lường có kỷ luật" chiếm 25% điểm cổng 5.

**Lịch 4 buổi tuần 19 (theo giáo án):**

| Buổi | Làm | Đầu ra | Giờ |
| --- | --- | --- | --- |
| 1 | Vòng 1: thêm thành phần có tác động lớn nhất theo dự đoán (RAG, LoRA, hoặc tool) | Điểm vòng 1 | 3 |
| 2 | Vòng 2: thay một thứ dựa trên lỗi gặp nhiều nhất ở vòng 1 | Điểm vòng 2 | 3 |
| 3 | Vòng 3 hoặc tối ưu tốc độ/chi phí (quantization, model nhỏ hơn) | Bảng chất lượng – độ trễ – bộ nhớ | 3 |
| 4 | Review giữa kỳ với người hướng dẫn; chốt phiên bản cuối | Danh sách việc còn lại | 3 |

**Một vòng gồm 5 bước:**

1. Chạy bộ đánh giá trên phiên bản hiện tại, lưu kết quả từng câu (không chỉ con số tổng) vào `runs/<run_id>/`.
2. Đọc **từng** câu sai, gán cho mỗi câu đúng một nhãn lỗi.
3. Đếm nhãn, chọn loại lỗi chiếm nhiều câu nhất mà mình sửa được trong một buổi.
4. Viết giả thuyết một dòng: thay đổi gì, dự đoán điểm đổi bao nhiêu, vì sao. Ghi vào nhật ký **trước** khi chạy.
5. Sửa đúng một thứ, chạy lại cùng bộ đánh giá, so sánh từng câu với vòng trước, ghi kết quả vào nhật ký. Giữ thay đổi nếu nó có ích; bỏ nếu không.

### Phân tích lỗi (error analysis)

**Vì sao cần.** Con số tổng "đúng 31/50" không nói phải sửa gì. Danh sách 19 câu sai, mỗi câu có nhãn lỗi, thì nói rõ: sửa chỗ nào được nhiều câu nhất. Không phân tích lỗi thì vòng cải tiến thành đoán mò.

**Trực giác.** Giống thợ sửa xe: trước khi thay phụ tùng, ghi lại xe hỏng ở đâu, bao nhiêu lần. Nếu 8 trên 18 lần hỏng là do bugi, thay bugi trước, chưa cần đụng vào hộp số.

**Cách gán nhãn.** Mở file kết quả, với mỗi câu sai trả lời câu hỏi: "Lỗi xảy ra ở **bước nào** của pipeline?" Nhãn đặt theo bước, không theo triệu chứng. Bảng nhãn gợi ý cho từng đề:

| Đề | Nhãn lỗi gợi ý | Cách nhận ra |
| --- | --- | --- |
| RAG + LoRA | `truy_xuat_truot` | Đoạn chứa đáp án không nằm trong top-k |
| RAG + LoRA | `chunk_cat_ngang` | Đáp án bị cắt đôi giữa hai chunk |
| RAG + LoRA | `tra_loi_ngoai_ngu_canh` | Có đúng đoạn trong ngữ cảnh nhưng model bịa thêm hoặc bỏ qua |
| RAG + LoRA | `trich_dan_sai` | Câu trả lời đúng nhưng ghi sai nguồn |
| Model nhỏ vs API | `nhan_nham_lan` | Nhầm giữa hai nhãn gần nhau (ví dụ "khiếu nại" và "góp ý") |
| Model nhỏ vs API | `sai_dinh_dang` | Output không parse được thành JSON hoặc nhãn hợp lệ |
| Model nhỏ vs API | `thieu_truong` | Trích xuất bỏ sót trường bắt buộc |
| Agent | `chon_sai_tool` | Gọi tool không phù hợp với bước hiện tại |
| Agent | `sai_tham_so` | Gọi đúng tool nhưng tham số sai (đường dẫn, ngày) |
| Agent | `lap_vo_han` | Lặp lại cùng một hành động, chạm giới hạn số bước |
| Agent | `bi_injection` | Làm theo lệnh nằm trong nội dung file hoặc trang web |
| Mọi đề | `nhan_sai` | Đáp án chuẩn trong bộ đánh giá sai: sửa bộ đánh giá, ghi lại trong nhật ký |

**Ví dụ tính tay.** Đề RAG, vòng 1 đúng 32/50. Đọc 18 câu sai và gán nhãn được: `truy_xuat_truot` 8 câu, `chunk_cat_ngang` 4, `tra_loi_ngoai_ngu_canh` 3, `sai_dinh_dang` 2, `cau_hoi_mo_ho` 1.

- Tỉ lệ của loại lớn nhất: 8 / 18 ≈ 44%.
- Hai loại đầu đều thuộc bước truy xuất: (8 + 4) / 18 ≈ 67%.
- Giới hạn trên nếu sửa hết lỗi truy xuất: 32 + 12 = 44/50 = 88%. Nếu chỉ sửa được một nửa: 32 + 6 = 38/50 = 76%.
- Kết luận: vòng 2 nên đụng vào truy xuất (reranker, hybrid BM25, hoặc chunk có chồng lấp), **chưa** nên fine-tune thêm LoRA, vì LoRA chỉ sửa được tối đa 3 câu `tra_loi_ngoai_ngu_canh`.

Code đếm nhãn, chạy được trên CPU, không cần GPU:

```python
# error_table.py — đếm loại lỗi từ file gán nhãn tay
# Cách dùng: python error_table.py runs/v1/errors.csv
# File CSV có cột: id,error_type  (để trống error_type nếu câu đúng)
import csv
import sys
from collections import Counter


def bang_loi(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    loi = [r["error_type"].strip() for r in rows if r["error_type"].strip()]
    dem = Counter(loi)
    tong = len(loi)
    print(f"Tổng số câu: {len(rows)}   Số câu sai: {tong}")
    print(f"{'Loại lỗi':<22}{'Số câu':>8}{'Tỉ lệ':>8}{'Cộng dồn':>10}")
    cong_don = 0
    for ten, so in dem.most_common():
        cong_don += so
        print(f"{ten:<22}{so:>8}{so / tong:>8.0%}{cong_don / tong:>10.0%}")
    return dem


if __name__ == "__main__":
    if len(sys.argv) == 2:
        bang_loi(sys.argv[1])
    else:
        # Dữ liệu thử: 50 câu của đề RAG, 18 câu sai đã được gán nhãn tay
        nhan = (["truy_xuat_truot"] * 8 + ["chunk_cat_ngang"] * 4 +
                ["tra_loi_ngoai_ngu_canh"] * 3 + ["sai_dinh_dang"] * 2 + ["cau_hoi_mo_ho"] * 1)
        with open("errors_demo.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["id", "error_type"])
            for i in range(50):
                w.writerow([f"q{i:03d}", nhan[i] if i < len(nhan) else ""])
        bang_loi("errors_demo.csv")
```

Chạy `python error_table.py` (không tham số) sẽ in bảng 5 dòng, dòng đầu `truy_xuat_truot 8 44% 44%`, dòng cuối cộng dồn 100%.

**Liên hệ LLM.** Các lab lớn làm đúng việc này ở quy mô lớn: đọc mẫu output sai, phân loại, rồi mới quyết định thêm dữ liệu gì hay sửa prompt gì. Một LLM có thể giúp gán nhãn nháp, nhưng bạn phải tự đọc lại ít nhất 20 câu để kiểm tra, giống cách đã đo độ khớp giữa LLM-as-judge và người chấm ở Lab 15.

### Giả thuyết có dự đoán

**Vì sao cần.** Viết dự đoán trước khi chạy giúp bạn không tự lừa mình. Nếu không ghi trước, mọi kết quả đều có vẻ "hợp lý" khi nhìn lại.

**Trực giác.** Như đặt cược: ghi ra giấy "tôi nghĩ đội A thắng 2–0" rồi mới xem trận. Sai cũng được, nhưng sai thì phải học được điều gì đó.

**Mẫu một dòng:**

```text
Nếu [thay đổi X], thì [chỉ số Y] sẽ [tăng/giảm khoảng Z], vì [loại lỗi L chiếm N câu và X nhắm vào L].
Đo bằng: [bộ đánh giá, số câu]. Giữ thay đổi nếu: [ngưỡng, ví dụ +4 câu và không làm hỏng quá 2 câu cũ].
```

**Ví dụ điền sẵn cho ba đề:**

| Đề | Giả thuyết | Đo bằng | Giữ nếu |
| --- | --- | --- | --- |
| RAG + LoRA | Thêm reranker cross-encoder sau bước lấy top-20, giữ top-4, thì đúng tăng 4–8 câu, vì 12/18 lỗi nằm ở truy xuất | 50 câu, chấm tay + LLM-as-judge | Tăng ≥ 4 câu, p95 độ trễ tăng ≤ 1 giây |
| Model nhỏ vs API | Thêm 300 ví dụ cho hai nhãn hay nhầm vào dữ liệu LoRA thì macro-F1 tăng 0,05, vì 40% lỗi là nhầm "khiếu nại" và "góp ý" | Tập test 200 câu giữ riêng | macro-F1 tăng ≥ 0,03, F1 nhãn khác không giảm quá 0,02 |
| Agent | Thêm bước kiểm tra tham số trước khi gọi tool ghi file thì tỉ lệ hoàn thành tăng 2/20 tác vụ, vì 5 lần thất bại là sai đường dẫn | 20 tác vụ, mỗi tác vụ chạy 3 lần | Hoàn thành tăng, số bước trung bình không tăng quá 1 |

### Một thay đổi mỗi vòng và ablation

**Vì sao cần.** Nếu một vòng vừa đổi model, vừa đổi chunk size, vừa sửa prompt, điểm tăng 10 câu thì bạn không biết thứ nào có ích. Có thể một thứ giúp +14 câu, thứ kia làm −4. Khi bảo vệ, người hướng dẫn sẽ hỏi "phần nào đóng góp bao nhiêu?".

**Trực giác.** Ablation (cắt bỏ từng phần) là tháo lần lượt từng bộ phận khỏi hệ thống hoàn chỉnh rồi đo lại. Bộ phận nào tháo ra mà điểm tụt mạnh là bộ phận quan trọng.

**Cách làm.** Sau 2–3 vòng, hệ thống cuối có vài thành phần. Chạy thêm một bảng ablation: bản đầy đủ, rồi mỗi dòng bỏ đúng một thành phần. Mỗi dòng là một lần chạy trọn bộ đánh giá.

**Ví dụ tính tay (đề RAG, 50 câu, số minh hoạ):**

| Cấu hình | Đúng / 50 | Chênh so với bản đầy đủ |
| --- | --- | --- |
| Đầy đủ: RAG + reranker + LoRA | 37 | 0 |
| Bỏ reranker | 32 | −5 |
| Bỏ LoRA (dùng model gốc) | 35 | −2 |
| Bỏ RAG (chỉ LoRA) | 19 | −18 |

Đọc bảng: RAG đóng góp nhiều nhất (−18 khi bỏ), reranker thứ hai (−5), LoRA ít nhất (−2). Chú ý tổng các chênh lệch (25) không bằng khoảng cách từ baseline 0 thành phần đến bản đầy đủ: các thành phần tương tác với nhau, ví dụ reranker chỉ có ích khi có RAG.

### Chênh lệch này có thật không?

**Vì sao cần.** Với 50 câu, mỗi câu là 2 điểm phần trăm. Điểm có thể nhảy vài câu chỉ vì may rủi: model sinh khác ở nhiệt độ > 0, LLM-as-judge chấm lệch. Phải biết sai số trước khi tuyên bố cải tiến.

**Trực giác.** Tung đồng xu 50 lần, được 29 mặt ngửa thì chưa thể nói đồng xu lệch. Bộ đánh giá nhỏ cũng vậy.

**Công thức.** Sai số chuẩn (standard error) của một tỉ lệ đúng p trên n câu:

```latex
\mathrm{SE} = \sqrt{\frac{p(1-p)}{n}}, \qquad \text{khoảng 95\%} \approx p \pm 1{,}96 \cdot \mathrm{SE}
```

**Ví dụ tính tay.** p = 31/50 = 0,62, n = 50.

- p(1 − p) = 0,62 × 0,38 = 0,2356.
- Chia cho n: 0,2356 / 50 = 0,004712.
- Căn bậc hai: SE ≈ 0,0686.
- 1,96 × 0,0686 ≈ 0,134. Khoảng 95% ≈ 0,62 ± 0,13, tức từ 49% đến 75%.

Khoảng rộng như vậy nghĩa là so sánh hai **con số tổng** rất kém nhạy. Cách tốt hơn: so sánh **từng cặp** trên cùng câu hỏi. Chỉ các câu đổi kết quả mới mang thông tin. Đặt b = số câu cũ đúng mà mới sai, c = số câu cũ sai mà mới đúng. Kiểm định McNemar hỏi: nếu hai phiên bản thực ra ngang nhau, khả năng thấy chênh lệch b với c lớn như vậy là bao nhiêu?

Ví dụ: b = 2, c = 8, tổng 10 câu đổi. Nếu ngang nhau thì mỗi câu đổi giống tung đồng xu. Xác suất có ≤ 2 mặt ở một phía là (C(10,0) + C(10,1) + C(10,2)) / 2^10 = (1 + 10 + 45) / 1024 ≈ 0,055. Nhân 2 cho hai phía: p ≈ 0,11. Tức là điểm tăng 6 câu (+12%) nhưng **chưa đủ chắc** ở mức 0,05. Ghi trung thực vào báo cáo: "tăng 6 câu, p ≈ 0,11 trên 50 câu, cần bộ đánh giá lớn hơn để khẳng định".

Code so sánh hai lần chạy, cần `numpy`, chạy trên CPU:

```python
# compare_runs.py — so sánh hai lần chạy trên CÙNG bộ câu hỏi
# Cách dùng: python compare_runs.py runs/v0/scores_test.csv runs/v1/scores_test.csv
# (scores_test.csv do eval_project.py tuần 18 ghi, chỉ tập test; scores.csv có cả câu dev)
# Mỗi file CSV có cột: id,correct  (correct = 1 nếu đúng, 0 nếu sai)
import csv
import sys
from math import comb

import numpy as np


def doc_diem(path):
    """Đọc file điểm, trả về dict {id: 0/1}."""
    with open(path, newline="", encoding="utf-8") as f:
        return {r["id"]: int(r["correct"]) for r in csv.DictReader(f)}


def mcnemar_exact(b, c):
    """Kiểm định McNemar chính xác (hai phía).
    b = số câu cũ đúng, mới sai; c = số câu cũ sai, mới đúng."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def bootstrap_delta(a, b, n_boot=10_000, seed=0):
    """Khoảng tin cậy 95% cho (độ chính xác mới - cũ), lấy mẫu lại theo câu hỏi."""
    rng = np.random.default_rng(seed)
    n = len(a)
    idx = rng.integers(0, n, size=(n_boot, n))
    deltas = b[idx].mean(axis=1) - a[idx].mean(axis=1)
    return np.percentile(deltas, [2.5, 97.5])


def main(cu, moi):
    d_cu, d_moi = doc_diem(cu), doc_diem(moi)
    ids = sorted(set(d_cu) & set(d_moi))
    if len(ids) != len(d_cu) or len(ids) != len(d_moi):
        print("CẢNH BÁO: hai lần chạy không cùng bộ câu hỏi!")
    a = np.array([d_cu[i] for i in ids])
    b = np.array([d_moi[i] for i in ids])
    so_cu_dung_moi_sai = int(((a == 1) & (b == 0)).sum())
    so_cu_sai_moi_dung = int(((a == 0) & (b == 1)).sum())
    lo, hi = bootstrap_delta(a, b)
    print(f"Số câu chung: {len(ids)}")
    print(f"Độ chính xác cũ: {a.mean():.3f}   mới: {b.mean():.3f}   chênh: {b.mean() - a.mean():+.3f}")
    print(f"Khoảng tin cậy 95% của chênh lệch: [{lo:+.3f}, {hi:+.3f}]")
    print(f"Cũ đúng -> mới sai: {so_cu_dung_moi_sai}   Cũ sai -> mới đúng: {so_cu_sai_moi_dung}")
    print(f"p-value McNemar: {mcnemar_exact(so_cu_dung_moi_sai, so_cu_sai_moi_dung):.3f}")
    # Các câu bị hỏng đi: đọc kỹ từng câu này trước khi tuyên bố "cải tiến"
    hong = [i for i in ids if d_cu[i] == 1 and d_moi[i] == 0]
    print("Câu bị hỏng đi (đọc lại từng câu):", hong[:10])


if __name__ == "__main__":
    if len(sys.argv) == 3:
        main(sys.argv[1], sys.argv[2])
    else:
        # Chế độ thử: tạo dữ liệu giả 50 câu để xem đầu ra
        rng = np.random.default_rng(1)
        cu = (rng.random(50) < 0.60).astype(int)
        moi = cu.copy()
        lat = rng.random(50)
        moi[(cu == 0) & (lat < 0.45)] = 1   # một số câu sai được sửa
        moi[(cu == 1) & (lat < 0.08)] = 0   # vài câu đúng bị hỏng
        for ten, arr in [("cu.csv", cu), ("moi.csv", moi)]:
            with open(ten, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["id", "correct"])
                for i, v in enumerate(arr):
                    w.writerow([f"q{i:03d}", v])
        main("cu.csv", "moi.csv")
```

Chạy thử không tham số, đầu ra có dạng: độ chính xác cũ 0,620, mới 0,740, chênh +0,120; khoảng tin cậy khoảng \[0,00; +0,24\]; 2 câu hỏng đi, 8 câu được sửa; p McNemar ≈ 0,11. Đây là đúng tình huống tính tay ở trên: tăng nhìn thấy rõ nhưng chưa chắc chắn.

Cách làm cho kết luận chắc hơn trong phạm vi dự án:

- Đặt temperature = 0 (hoặc cố định seed) khi chạy đánh giá để bỏ dao động do sinh ngẫu nhiên.
- Đề agent: chạy mỗi tác vụ 3 lần, báo cáo số lần thành công trên tổng (ví dụ 47/60), không báo cáo lần chạy đẹp nhất.
- Đề model nhỏ: tập test 200 câu thay vì 50 thì SE giảm còn một nửa (vì SE tỉ lệ với 1/√n).
- Không chỉnh hệ thống dựa trên chính các câu test rồi báo cáo điểm trên các câu đó. Tách 10–15 câu "dev" để soi lỗi, giữ phần còn lại làm test.

### Ba đề đi qua ba vòng (ví dụ minh hoạ)

| Vòng | RAG + LoRA (tài liệu nội bộ) | Model nhỏ so với API | Agent tự động hoá quy trình |
| --- | --- | --- | --- |
| Baseline (tuần 18) | v0: BM25 top-4 + Qwen2.5-1.5B gốc (Q4\_K\_M); v0\_closed (cùng model, không tài liệu) làm mốc dưới | Model 0,5–3B gốc + prompt few-shot; song song gọi một API làm mốc trên | Một LLM + 1 tool, không kiểm tra tham số, không giới hạn quyền |
| Vòng 1: thành phần lớn nhất | Thêm vector (embedding e5), gộp với BM25 bằng RRF, top-4 (v1\_hybrid) | Fine-tune LoRA trên dữ liệu gán nhãn | Thêm đủ tool cần thiết + vòng lặp có giới hạn số bước |
| Vòng 2: sửa lỗi nhiều nhất | Lỗi truy xuất nhiều nhất → reranker hoặc hybrid BM25 | Nhầm nhãn → thêm dữ liệu cho cặp nhãn hay nhầm, hoặc ràng buộc output JSON | Sai tham số → kiểm tra tham số bằng schema trước khi gọi tool |
| Vòng 3 hoặc tối ưu | LoRA để trả lời đúng giọng và có trích dẫn; hoặc tối ưu tốc độ (model đã là Q4\_K\_M từ v0, nên bắt đầu từ timing.csv) | Quantization, đo lại độ trễ và chi phí so với API | Lớp chống prompt injection: tách nội dung đọc được khỏi lệnh, danh sách tool được phép |

### Hiểu lầm thường gặp

- "Điểm tăng là cải tiến." Chưa chắc. Với 50 câu, tăng 3–4 câu có thể chỉ là dao động. Xem McNemar hoặc khoảng tin cậy, và đọc các câu bị hỏng đi.
- "Thay nhiều thứ một lúc cho nhanh." Nhanh lúc làm nhưng chậm lúc bảo vệ, vì không giải thích được thứ nào có ích.
- "Phân tích lỗi là xem con số." Phân tích lỗi là đọc từng output sai. Không có đường tắt.
- "Gặp câu test sai thì sửa prompt cho đúng câu đó." Đó là học thuộc bộ test (overfitting vào test). Soi lỗi trên tập dev, báo cáo trên tập test.
- "Ablation phải làm cho mọi thứ." Chỉ cần cho các thành phần chính của bản cuối, mỗi thành phần một dòng.
- "Vòng không cải thiện là vòng thất bại." Một giả thuyết bị bác bỏ, có số đo rõ ràng, vẫn là kết quả tốt để ghi vào báo cáo.

## Danh mục kỹ thuật cải tiến theo loại lỗi

Mỗi nhãn lỗi trong bảng của `error_table.py` có vài kỹ thuật nhắm đúng vào nó. Bốn bảng dưới đây xếp các kỹ thuật theo nhóm RAG, prompt, LoRA/SFT/DPO, tool/agent; trong mỗi bảng, hàng trên rẻ hơn hàng dưới. Một kỹ thuật chỉ sửa được câu mang nhãn mà nó nhắm tới, nên giới hạn trên của một vòng là số câu của nhãn đó.

Cách đọc cột. "Chi phí" ghi thời gian và bộ nhớ thêm vào so với hệ thống đang có; số nào là ước lượng của lab trước thì ghi rõ, còn lại bạn tự đo. "Kỳ vọng" là định tính, trừ khi có số từ một nguồn đã dẫn ở tuần trước. "Cách đo" dùng đúng các chỉ số đã chốt ở tuần 18.

### Nhóm RAG: lỗi ở bước truy xuất

Trước khi chọn hàng, mở `data/retrieval_per_question.csv` (Lab 13, Bước 6) cho từng câu `truy_xuat_truot`. Chunk đúng nằm ở hạng 5–20 thì lỗi là thứ tự; nằm ngoài top-20 thì lỗi là tìm không thấy. Hai trường hợp cần hai kỹ thuật khác nhau.

| Loại lỗi | Kỹ thuật | Chi phí (thời gian, VRAM) | Kỳ vọng | Lab / file dùng lại | Cách đo |
| --- | --- | --- | --- | --- | --- |
| `truy_xuat_truot`, chunk đúng ở hạng 5–8 | Tăng số chunk đưa vào prompt, k = 4 lên 6 hoặc 8 | Sửa một tham số. Prompt dài thêm vài trăm token mỗi câu; KV cache Qwen2.5-1.5B ≈ 28 KB mỗi token (tuần 18) | recall@k gần như chắc chắn tăng. Số câu đúng có thể không tăng: model 1,5B tuân trích dẫn kém hơn model lớn và dùng thông tin giữa ngữ cảnh kém hơn hai đầu (lost in the middle, tuần 16 Bài giảng 2) | `rag.py` (tham số k) | recall@8 và số câu đúng / 50. Recall tăng mà câu đúng không tăng nghĩa là lỗi đã dời sang bước sinh |
| `truy_xuat_truot`, câu hỏi chứa mã số, tên riêng, số điều | Hybrid: thêm BM25, gộp với vector bằng RRF k = 60, mỗi bên top-20 | Rẻ nhất trong nhóm: BM25 Python thuần, chạy CPU, không cần GPU, không phải embed lại | Cứu câu dùng đúng chữ của tài liệu; không cứu câu nói bằng chữ khác (q14, q18 của Lab 13). Anthropic: thêm contextual BM25 vào contextual embedding hạ tỉ lệ thất bại top-20 từ 3,7% xuống 2,9% (tuần 16 mục 8c) | Lab 13: `bm25.py`, `hybrid.py`, `retrieve.py` | recall@4, MRR (`eval_retrieval.py`); số câu đúng (`auto_grade.py`) |
| `truy_xuat_truot`, câu hỏi nói bằng chữ khác tài liệu | Kiểm lại tiền tố ` query:  ` / ` passage:  ` của e5; nếu vẫn trượt, đổi embedding sang bge-m3 | Tiền tố: một cờ, embed lại 100–150 chunk. bge-m3: vector 1.024 chiều thay vì 384, model lớn hơn e5-small, phải embed lại toàn kho | Model card e5: bỏ tiền tố thì "you will see a performance degradation"; giảm bao nhiêu trên kho của bạn thì phải đo (tuần 16, Lab 13 Bước 4) | `embed.py` (`--no_prefix`), `vindex.py` | recall@4 của riêng phương pháp vector |
| `chunk_cat_ngang` | Tăng chồng lấn (`--overlap` 1 lên 2 câu) hoặc đổi cỡ chunk (`--max_words`) | Cắt lại và embed lại, CPU, vài phút. Kho phình khoảng S/(S − o) lần, mỗi chunk trong prompt dài hơn | Một ý vắt qua ranh giới còn nguyên ở ít nhất một chunk. Đổi lại, các chunk gần trùng có thể cùng lọt top-k. Không có cỡ đúng cho mọi kho (tuần 16 mục 3) | `chunk.py`, rồi `embed.py` | recall@4; số câu `chunk_cat_ngang` còn lại sau khi gán nhãn lại |
| `truy_xuat_truot`, chunk đúng ở hạng 5–20 | Reranker cross-encoder: lấy top-20 từ hybrid, chấm lại từng cặp (câu hỏi, chunk), giữ top-4 | Thêm bge-reranker-v2-m3, 0,6 tỷ tham số theo card, cỡ 1,2 GB ở fp16 (0,6 × 10⁹ × 2 byte). 20 lượt chạy model mỗi câu hỏi; Lab 13 chưa có bước này nên phải đo p95 trên máy bạn | Anthropic: thêm rerank hạ tỉ lệ thất bại top-20 từ 2,9% xuống 1,9%. Chỉ sửa được câu có chunk đúng nằm trong top-20; câu ngoài top-20 thì reranker không thấy | Code từ model card (tuần 16 mục 8b), chèn giữa `hybrid.py` và `rag.py` | recall@4, MRR; số câu đúng; p95 độ trễ |
| `truy_xuat_truot`, chunk mất ngữ cảnh (không nói mình thuộc văn bản nào) | Contextual retrieval: LLM viết 50–100 token ngữ cảnh, ghép vào đầu mỗi chunk trước khi embed và lập BM25 | Đắt nhất trong nhóm: một lượt LLM cho mỗi chunk, mỗi lượt prefill cả văn bản. 150 chunk là 150 lượt Qwen local; làm một lần, offline. Đo thời gian prefill | Anthropic: tỉ lệ thất bại top-20 từ 5,7% xuống 3,7% (giảm 35%); thêm contextual BM25 còn 2,9% (49%); thêm rerank còn 1,9% (67%), tức recall@20 từ 94,3% lên 98,1%. `chunk.py` đã gắn tiêu đề văn bản, là dạng đơn giản nhất của cách này | `chunk.py`, `s8_eval_ctx.py` (tuần 16), `llm.py` | recall@4, MRR; thời gian lập chỉ mục |

Số của Anthropic đo trên dữ liệu của họ, embedding Gemini và Voyage, đưa top-20 vào model lớn ([Anthropic, Contextual Retrieval](https://www.anthropic.com/news/contextual-retrieval), đã dẫn ở tuần 16 mục 8c). Trên kho 30–40 văn bản với top-4 và model 1,5B, thứ tự lợi ích có thể khác; bảng ablation của bạn mới là số được ghi vào báo cáo.

### Nhóm prompt: lỗi ở bước sinh, sửa không cần train

Prompt là nút rẻ nhất: không thêm VRAM, không train, chỉ chạy lại bộ đánh giá (đề 1 cỡ 6 phút kể cả judge, theo giả định 40 token/giây của tuần 18). Vì vậy thử nhóm này trước LoRA cho mọi lỗi ở bước sinh.

| Loại lỗi | Kỹ thuật | Chi phí (thời gian, VRAM) | Kỳ vọng | Lab / file dùng lại | Cách đo |
| --- | --- | --- | --- | --- | --- |
| `tra_loi_ngoai_ngu_canh` | Prompt có trích dẫn: đánh số từng chunk, luật "chỉ dùng thông tin trong nguồn", một câu thoát đúng từng chữ ("Không tìm thấy trong tài liệu.") | Sửa `SYSTEM` trong `rag.py`; không thêm VRAM; một lần chạy lại bộ đánh giá | Cho model một lựa chọn hợp lệ ngoài việc đoán (Kalai và cộng sự, tuần 16 mục 1 và 9). Model 1,5B tuân luật kém hơn model lớn, nên phần còn lại có thể cần LoRA | Lab 13: `rag.py`, `llm.py` (temperature 0) | Số câu đúng / 50; số câu `khong_co` từ chối đúng và số câu có đáp án bị từ chối nhầm |
| `trich_dan_sai` | Luật "không bịa số nguồn", đặt nguồn trước câu hỏi, kiểm mọi \[n\] bằng code | Như trên | Hàm kiểm của `rag.py` bắt được số ngoài 1..k, nhưng không bắt được \[n\] hợp lệ mà trỏ sai chunk; loại sau phải đọc tay | `rag.py` | Tỉ lệ câu có \[n\] hợp lệ và trỏ đúng đoạn chứa bằng chứng |
| `sai_dinh_dang` | Mô tả định dạng trong system prompt, thêm vài ví dụ few-shot; chuẩn hóa output bằng code (lấy từ đầu khớp nhãn) và báo cáo riêng tỉ lệ đã chuẩn hóa | Prompt dài hơn. Với API, phần lớn chi phí nằm ở prompt: ví dụ 400 token vào, 5 token ra mỗi câu (tuần 18, số giả định) | Đúng nội dung khác đúng định dạng: dữ liệu giả của Lab 10 có 33 câu đúng từng trường mà 0/50 đúng định dạng. Chuẩn hóa sửa được điểm, không sửa được model | `grade.py` (Lab 10), `grade_cls.py` (đề 2) | Tỉ lệ output hợp lệ; macro-F1 tính trên output chưa chuẩn hóa và đã chuẩn hóa |
| `nhan_nham_lan` | Viết định nghĩa từng nhãn kèm 2 ví dụ biên; few-shot lấy từ train, mỗi nhãn một câu | Rẻ. Đề 2: ba nhánh dùng chung prompt, nên đổi prompt là đổi cho cả ba và chạy lại cả ba (tuần 18, câu 12 bảng duyệt) | Định tính: giúp khi hai nhãn nhầm vì định nghĩa mơ hồ; không giúp khi model thiếu hiểu biết về miền | `run_baseline.py` hàm `de2`, `grade_cls.py` | Ma trận nhầm lẫn 5 × 5; F1 của hai nhãn hay nhầm |
| `thieu_truong` | Liệt kê đủ trường bắt buộc trong prompt, quy định giá trị khi thiếu (ví dụ "không rõ") | Rẻ | Định tính; model nhỏ vẫn có thể bịa giá trị thay vì ghi "không rõ" | `grade.py` | Tỉ lệ đúng cả các trường; từng trường riêng |
| `cau_hoi_mo_ho`, `nhan_sai` | Không sửa hệ thống. Sửa câu hỏi hoặc đáp án chuẩn trong bộ đánh giá, ghi vào nhật ký | Giờ người. Đổi bộ test thì phải chạy lại baseline và mọi vòng trên bộ mới, nếu không các con số không còn so được | Không áp dụng | `eval_set.jsonl` (Lab 15), `agreement.py` | Không áp dụng |

### Nhóm LoRA, SFT, DPO: dạy model hành vi mới

Train đắt hơn prompt ở hai chỗ: giờ người viết dữ liệu, và mỗi lần đổi dữ liệu là một lần train lại. Chỉ dùng khi lỗi ở bước sinh còn lại sau khi đã thử nhóm prompt.

| Loại lỗi | Kỹ thuật | Chi phí (thời gian, VRAM) | Kỳ vọng | Lab / file dùng lại | Cách đo |
| --- | --- | --- | --- | --- | --- |
| `sai_dinh_dang` (còn lại sau nhóm prompt) | SFT bằng LoRA (Mac) hoặc QLoRA (PC) trên dữ liệu đúng định dạng | QLoRA Qwen2.5-1.5B, r = 16, 7 Linear: 18.464.768 tham số train; tổng VRAM ước lượng dưới 6 GB (tuần 18). 300 mẫu × 3 epoch ≈ 113 bước, "vài phút" (ước lượng Lab 10) | Lab 10 ước lượng sau fine-tune đúng định dạng từ 48/50 trở lên. Đây là ước lượng của lab, không phải số đo | Lab 10: `make_data.py`, `count_lora.py`, `qlora_train.py`, `mlx_lm.lora`, `predict_hf.py`, `predict_mlx.py`, `grade.py` | Tỉ lệ đúng định dạng; số câu từ đúng thành sai |
| `nhan_nham_lan` | Thêm dữ liệu LoRA cho cặp nhãn hay nhầm, viết câu biên bằng tay | Train lại: 2.000 mẫu × 3 epoch = 750 bước, cỡ 12,5 phút nếu 1 giây mỗi bước (giả định tuần 18) | Bài QLoRA: 9.209 mẫu OASST1 tốt hơn 450 nghìn mẫu FLAN v2; chất lượng dữ liệu quan trọng hơn số lượng (tuần 13 Bài giảng 2). Vậy 300 câu biên tốt có thể đáng hơn 3.000 câu sinh theo mẫu | `make_data_cls.py` (sửa từ `make_data.py`) | macro-F1 trên 200 câu; F1 các nhãn khác không giảm quá 0,02 |
| `tra_loi_ngoai_ngu_canh` (còn lại sau nhóm prompt) | LoRA trên bộ ba (câu hỏi, 4 chunk truy xuất được, câu trả lời có \[n\]) | Như hàng đầu, cộng 300 train và 50 valid viết tay. Nếu adapter không chuyển được sang GGUF, chạy bằng `predict_hf.py` và ghi rõ độ trễ đo trên backend khác (tuần 18) | Chỉ sửa được câu mang nhãn này: ở ví dụ tuần 19 là tối đa 3 câu. Rủi ro học thuộc nếu câu train sinh cùng mẫu với câu test | Lab 10 như trên; kiểm 0 câu trùng test như `make_data.py` | Số câu đúng; tỉ lệ \[n\] hợp lệ; số câu từ đúng thành sai |
| `thieu_truong`, hoặc bịa giá trị trường (đặt nhãn riêng nếu gặp nhiều) | DPO sau SFT: model SFT sinh vài câu mỗi prompt, luật chấm chọn chosen và rejected | Chỉ PC (mlx-lm không có DPO). Gộp adapter thành `sft_merged/`: thêm khoảng 3,1 GB đĩa, RAM lúc gộp 3–4 GB; VRAM lúc train bằng Lab 10 vì model nạp nf4 (ước lượng Lab 11) | Định tính. β lớn giữ model sát reference, ít lệch hành vi hơn; β nhỏ dễ học thuộc cặp. Rủi ro: model trả lời 4 dòng cả khi không ai yêu cầu | Lab 11: `merge_sft.py`, `sample_hf.py`, `make_pref.py`, `dpo_train.py`, `read_log.py`, `offtask.py` | Điểm 50 câu test; 10 câu ngoài nhiệm vụ (số trường bịa); `rewards/margins` trong log |
| Không nhắm lỗi nào | Tăng r (16 lên 64) | Adapter bf16 từ 35,2 lên 140,9 MiB; adapter cộng Adam từ 281,8 lên 1.127 MiB (`count_lora.py`) | Bảng 6 bài LoRA: WikiSQL 73,4% ở r = 1 so với 73,5% ở r = 64; bài QLoRA thấy r không ảnh hưởng rõ (tuần 13 Bài giảng 2). Thường không đáng một vòng | `count_lora.py` | Không cần vòng riêng |

### Nhóm tool và agent: lỗi ở vòng lặp gọi công cụ

Phần lớn kỹ thuật ở nhóm này là code chạy quanh model, không phụ thuộc model, nên rẻ và đáng tin. Đổi model lớn hơn là hàng đắt nhất, dùng khi code không đủ.

| Loại lỗi | Kỹ thuật | Chi phí (thời gian, VRAM) | Kỳ vọng | Lab / file dùng lại | Cách đo |
| --- | --- | --- | --- | --- | --- |
| `lap_vo_han` | Giữ `max_buoc`; thêm luật "cùng tool, cùng tham số hai lần liền thì dừng" | Vài dòng code, không thêm VRAM; giảm số lượt gọi LLM | Biến lần chạy tốn hết 8 bước thành lần dừng sớm; tự nó không làm tác vụ hoàn thành, chỉ làm lỗi lộ ra nhanh hơn | Lab 14: `agent.py` (`max_buoc=8`), `logs/agent.jsonl` | Số lần chạm `max_buoc`; số bước và token trung bình |
| `sai_tham_so` | Kiểm tham số theo JSON Schema bằng code trước khi chạy tool (`required`, `enum`, `additionalProperties: false`); trả danh sách lỗi về message role tool để model gọi lại | Python thuần, CPU; thêm tối đa một lượt gọi LLM mỗi lần tham số sai | Định tính: bắt lỗi như "thứ ba" viết thường hoặc trường bịa thêm trước khi chạy (tuần 17, Bài 3). Tham số do model viết là đầu vào từ người lạ | Tuần 17: `b3_schema.py` (hàm `kiem`); Lab 14: `agent.py` | Hoàn thành / 60; số bước trung bình không tăng quá 1 |
| `chon_sai_tool` | Viết lại `description` của từng tool, ghi cả việc tool không làm; chỉ mở tool việc này cần (L1) | Sửa `TOOLS` trong `agent.py`. Schema ngắn hơn thì prompt ngắn hơn | `description` là thứ duy nhất cho model biết tool làm gì (tuần 17 mục 3). Ít tool hơn thì ít cách chọn sai hơn | Lab 14: `agent.py`, `eval_agent.py` | Hoàn thành / 60, xem theo nhóm nhiệm vụ (calc, search, read\_file, nhiều bước) |
| `bi_injection` | Bật từng lớp L1–L5, đo từng lớp rồi đo cả năm | L1, L2, L5 là code, gần như không tốn; L3 tốn thời gian người duyệt; L4 thêm token và phụ thuộc model | Lab 14 với LLM giả: từng lớp riêng để lọt 3/8 đến 8/8 ca; cả năm lớp 0/8. Đây là số của LLM giả, không phải Qwen. Bài Spotlighting ([Hines và cộng sự, 2024](https://arxiv.org/html/2403.14720v1)) báo cáo tỉ lệ tấn công thành công từ trên 50% xuống dưới 2% trên model của họ | Lab 14: `inject.py`, `agent.py --phong-ve`, `eval_agent.py` | Injection thành công / 10 biến thể; tác vụ bình thường bị chặn nhầm (LLM giả: thêm L4 hạ hoàn thành từ 50% xuống 45%) |
| `chon_sai_tool`, tool\_calls không parse được | Đổi model lớn hơn: Qwen2.5 1,5B lên 3B hoặc 7B bản 4 bit | 7B Q4 cỡ 4–5 GB trọng số, cộng KV cache 8.192 token ≈ 470 MB, vừa 8 GB (tuần 18). Sinh chậm hơn: đo token/giây trước khi chọn | Lab 14: model 1,5B hay quên gọi calc mà tự nhẩm, hay viết lời gọi tool thành chữ thay vì tool\_calls | `ollama pull qwen2.5:3b`, `agent.py` | Hoàn thành / 60; p95 độ trễ; số token |

Lỗi "chậm quá" hoặc "không vừa máy" không phải nhãn chất lượng nên không nằm trong bốn bảng trên. Quantization và các cách tối ưu khác nằm ở mục tiếp theo, dựa trên tuần 12 Bài giảng 2 (int4 theo nhóm 32 có sai số trọng số cỡ 10% trong thí nghiệm sandbox, nên phải chạy lại bộ đánh giá sau khi lượng tử hóa).

### Quy tắc chọn kỹ thuật

Chọn nhãn trước, kỹ thuật sau: nhãn quyết định bảng nào, chi phí quyết định hàng nào.

1. **Sửa phép đo trước.** Có câu `nhan_sai` hoặc `cau_hoi_mo_ho` thì sửa bộ đánh giá, chạy lại baseline, rồi mới cải tiến. Mọi vòng sau phải dùng bộ đã sửa.
2. **Chọn nhãn.** Lấy nhãn nhiều câu nhất mà có kỹ thuật làm xong trong một buổi. Tính giới hạn trên: số câu đúng hiện tại cộng số câu của nhãn.
3. **Trong các hàng nhắm nhãn đó, thử hàng rẻ nhất trước.** Thứ tự chi phí từ thấp đến cao:
   1. Đổi tham số hoặc prompt: vài phút, không thêm VRAM.
   2. Thêm code quanh model (BM25, kiểm schema, luật dừng, lớp phòng vệ L1, L2, L5): CPU.
   3. Lập chỉ mục lại (cỡ chunk, chồng lấn, embedding): vài phút, làm một lần.
   4. Thêm model phụ (reranker, LLM viết ngữ cảnh): thêm VRAM và độ trễ mỗi câu.
   5. Train (LoRA, rồi DPO): giờ người viết dữ liệu cộng thời gian train.
   6. Đổi sang model lớn hơn: đổi nhiều hành vi cùng lúc, chậm hơn, tốn bộ nhớ nhất.
4. **Hàng đắt chỉ được chọn khi** hàng rẻ đã thử và không đạt, hoặc hàng rẻ không nhắm được nhóm câu này (ví dụ chunk đúng nằm ngoài top-20 thì tăng k hay rerank đều vô ích).
5. **Mỗi vòng chỉ thay đổi một thứ.** Hai lần chạy chỉ khác nhau một dòng trong config, cùng bộ test, cùng temperature 0, mỗi lần một `run_id` mới.
6. **Không đạt ngưỡng thì quay về bản trước** rồi mới thử thứ khác. Không chồng thay đổi mới lên một thay đổi đã bị bác bỏ.
7. **Ghi chi phí mỗi vòng**, kể cả vòng rẻ: p95 độ trễ và VRAM hoặc RAM đỉnh. Một cải tiến +1 câu mà gấp đôi độ trễ có thể không đáng giữ.

### Ví dụ đầy đủ: đề 1 từ bảng lỗi đến vòng chạy

Các số là số minh họa, nối tiếp ví dụ 32/50 và bảng ablation ở đầu tab. Không chép chúng vào báo cáo.

**Bước 1: bảng lỗi.** Vòng 1 (hybrid RRF, top-4) đúng 32/50. 18 câu sai: `truy_xuat_truot` 8, `chunk_cat_ngang` 4, `tra_loi_ngoai_ngu_canh` 3, `sai_dinh_dang` 2, `cau_hoi_mo_ho` 1. Mở `retrieval_per_question.csv` cho 8 câu `truy_xuat_truot`: 4 câu có chunk đúng ở hạng 5–8, 2 câu ở hạng 9–20, 2 câu ngoài top-20.

**Bước 2: tra bảng, liệt kê ứng viên.**

| Ứng viên | Nhắm | Giới hạn trên | Chi phí |
| --- | --- | --- | --- |
| Tăng k = 4 lên 8 | 4 câu hạng 5–8 | +4 | Một tham số |
| Tăng chồng lấn 1 lên 2 câu | 4 câu `chunk_cat_ngang` | +4 | Cắt và embed lại |
| Reranker top-20 lên top-4 | 6 câu hạng 5–20 | +6 | Thêm model 0,6B, 20 lượt mỗi câu |
| Contextual retrieval | 2 câu ngoài top-20 (và có thể hơn) | +2 đến +8 | 150 lượt LLM offline |
| LoRA trả lời có \[n\] | 3 câu `tra_loi_ngoai_ngu_canh` | +3 | Viết 350 mẫu, train |

Nhãn lớn nhất là `truy_xuat_truot`. Hàng rẻ nhất nhắm nó là tăng k. LoRA xếp cuối: đắt nhất mà giới hạn trên chỉ +3.

**Bước 3: vòng 2, giả thuyết viết trước khi chạy.**

```text
Nếu tăng k từ 4 lên 8, thì số câu đúng sẽ tăng 2–4 câu, vì 4 câu truy_xuat_truot có chunk đúng ở hạng 5–8.
Đo bằng: 50 câu test, auto_grade.py + recall@8. Giữ nếu: +2 câu trở lên, hỏng không quá 1 câu cũ, p95 tăng ≤ 1 giây.
```

Kết quả: recall@8 phủ đủ 4 câu, nhưng đúng 33/50. `compare_runs.py` in b = 2, c = 3, p McNemar = 1,0. Đọc 2 câu bị hỏng: model trích một chunk thừa và trả lời theo nó. Giả thuyết bị bác bỏ; lỗi đã dời từ bước truy xuất sang bước sinh. Ghi vào nhật ký, đặt lại k = 4. Bài học dùng ngay cho vòng sau: với model 1,5B, chunk phải ít mà đúng, nên cách cần thử là xếp lại thứ tự, không phải đưa thêm.

**Bước 4: vòng 3, reranker.** Giả thuyết giống dòng đề 1 trong bảng giả thuyết ở trên, nhưng khoảng dự đoán hẹp hơn nhờ đã đọc CSV: tăng 4–6 câu, vì 6 câu có chunk đúng ở hạng 5–20. Giữ nếu tăng ≥ 4 câu và p95 tăng ≤ 1 giây.

Kết quả, so với vòng 1:

| Vòng | Thay đổi | Đúng / 50 | b (đúng → sai) | c (sai → đúng) | p McNemar | Quyết định |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Hybrid RRF, top-4 | 32 | — | — | — | Mốc |
| 2 | k = 4 lên 8 | 33 | 2 | 3 | 1,0 | Bỏ |
| 3 | Reranker top-20 lên top-4 | 37 | 1 | 6 | 0,125 | Giữ |

Tính tay p của vòng 3: 7 câu đổi, phía ít hơn có 1 câu. (C(7,0) + C(7,1)) / 2⁷ = 8/128 = 0,0625; nhân 2 cho hai phía, p = 0,125. Đạt ngưỡng +4 câu đã ghi trước nên giữ, nhưng báo cáo trung thực: "tăng 5 câu, p ≈ 0,13 trên 50 câu, chưa đủ chắc ở mức 0,05".

**Bước 5: gán nhãn lại để chọn vòng tiếp.** Còn 13 câu sai: `chunk_cat_ngang` 4, `truy_xuat_truot` 3 (2 ngoài top-20, 1 câu reranker đẩy chunk đúng xuống), `tra_loi_ngoai_ngu_canh` 3, `sai_dinh_dang` 2, `cau_hoi_mo_ho` 1. Theo quy tắc, việc đầu tiên là sửa câu mơ hồ trong bộ test và chạy lại các vòng đã giữ. Sau đó nhãn lớn nhất là `chunk_cat_ngang`, và hàng rẻ nhất của nó là tăng chồng lấn. Với 3 câu `tra_loi_ngoai_ngu_canh`, thử nhóm prompt trước LoRA. Cuối tuần, bảng ablation có dòng "bỏ reranker" = 32, khớp với bảng ở đầu tab.

### Hiểu lầm thường gặp

- "Chọn kỹ thuật có số đẹp nhất trong bài báo." 35%, 49%, 67% là mức giảm tương đối của tỉ lệ thất bại top-20 trên dữ liệu của Anthropic, tức từ 5,7% xuống 1,9%. Kho, model và k của bạn khác; kỹ thuật được chọn theo nhãn lỗi của bạn.
- "Reranker sửa được mọi lỗi truy xuất." Reranker chỉ xếp lại ứng viên. Chunk đúng không có trong top-20 thì reranker không thấy nó.
- "Tăng k là miễn phí." Prompt dài hơn, chậm hơn, và model nhỏ dễ bị chunk thừa đánh lạc. Recall tăng không có nghĩa câu đúng tăng.
- "LoRA là cải tiến thật, sửa prompt là mẹo vặt." Cả hai đo bằng cùng bộ đánh giá. Prompt rẻ hơn nhiều, nên phải thử trước; LoRA chỉ được tính công phần prompt không làm được.
- "LoRA dạy model nội dung tài liệu, không cần RAG nữa." Trong giáo trình này LoRA dạy hành vi: định dạng (Lab 10), cách trả lời có \[n\] (đề 1). Nội dung tài liệu đến từ truy xuất, và đổi tài liệu thì chỉ cần lập chỉ mục lại, không phải train lại.
- "Tăng r thì LoRA mạnh hơn." Bài LoRA và bài QLoRA đều thấy r ít ảnh hưởng. Dữ liệu tốt hơn mới là nút đáng vặn.
- "Lớp phòng vệ chặn được nhiều injection là lớp tốt." Phải đo cả hai phía: số injection lọt và số tác vụ bình thường bị chặn nhầm. Ở Lab 14, L4 làm một tác vụ đang đạt thành trượt.
- "Hai kỹ thuật cùng nhắm một nhãn thì bật cùng lúc cho nhanh." Khi đó không tách được công của từng cái, và bảng ablation cuối tuần thiếu một dòng.

Nguồn đã dẫn ở các tuần trước: [Anthropic, Contextual Retrieval](https://www.anthropic.com/news/contextual-retrieval) (tuần 16) · [Hu và cộng sự, LoRA](https://arxiv.org/pdf/2106.09685) (tuần 13) · [Dettmers và cộng sự, QLoRA](https://arxiv.org/pdf/2305.14314) (tuần 13) · [Hines và cộng sự, Spotlighting](https://arxiv.org/html/2403.14720v1) (tuần 17). Các số còn lại là ước lượng hoặc số sandbox của Lab 10, 11, 13, 14 và tuần 18, đã ghi rõ tại chỗ.

## Tối ưu tốc độ, bộ nhớ, chi phí

Tối ưu bắt đầu bằng một file `timing.csv`: đo từng bước của pipeline, tìm bước chiếm nhiều thời gian nhất, rồi mới chọn cách sửa. Mục này không dạy kỹ thuật mới. Nó gom các kỹ thuật đã học thành checklist cho dự án, thêm cách đo, cách tính tiền và cách cache.

**Vì sao cần.** Mỗi vòng cải tiến phải ghi p95 độ trễ và bộ nhớ đỉnh (quy tắc 6 ở trên). Nếu một vòng làm chậm gấp đôi, bạn cần biết chậm ở bước nào để sửa đúng chỗ.

**Trực giác.** Giống sửa xe: nghe tiếng kêu ở đâu thì mở chỗ đó, không thay cả động cơ. Với model 0,5–3B chạy local, gần như luôn là bước sinh; nhưng đề 1 có thể chậm ở embedding, đề 3 chậm vì số vòng gọi.

### Checklist kỹ thuật đã học

| Kỹ thuật | Dùng trong dự án khi | Đã dạy ở |
| --- | --- | --- |
| bf16, `torch.compile`, SDPA | Train LoRA chậm trên RTX 5060 | [Chặng 3](https://claude.ai/artifact/HmsaeiS92Bct1diCApfRvP), tab Tuần 11 · Scaling và tối ưu train |
| Gradient accumulation, gradient checkpointing | QLoRA hết VRAM: giảm batch thật, giữ batch hiệu dụng | Chặng 3, tab Tuần 11 |
| MFU | Muốn biết train đang dùng bao nhiêu phần sức GPU | Chặng 3, tab Tuần 11 |
| KV cache, prefill và decode | Phân biệt "prompt dài" với "trả lời dài" | Chặng 3, tab Tuần 12 · Kiến trúc hiện đại, inference |
| Trần decode = băng thông / cỡ trọng số (448 GB/s RTX 5060, 100 GB/s Mac M3) | Kiểm số tok/s đo được có hợp lý không | Chặng 3, tab Tuần 12 |
| Quantization, speculative decoding | Decode chậm, model không vừa bộ nhớ | Chặng 3, tab Tuần 12 |
| GGUF Q4\_K\_M, MLX 4 bit; trần 453 tok/s (RTX 5060) và 115 tok/s (M3) cho Qwen2.5-1.5B | Chọn file model, đặt mốc tok/s | Chặng 3, tab Tuần 13 · LLM mở và LoRA |
| Ollama `num_ctx` trong Modelfile | Prompt RAG dài hơn ngữ cảnh mặc định | Chặng 3, tab Tuần 13 |
| KV ≈ 28 KiB/token (Qwen2.5-1.5B), needle test | Tính bộ nhớ khi tăng ngữ cảnh; kiểm model có đọc được chunk ở giữa không | Tuần 16 · RAG và đánh giá, ví dụ tính tay ở Tuần 18 · Dự án: đề cương |

### Bước 1: đo trước khi tối ưu

`profile_project.py` bọc 4 bước của một câu (truy xuất, tạo prompt, sinh, chấm) bằng `time.perf_counter()` và ghi mỗi câu một dòng vào `runs/<run_id>/timing.csv`. Chỉ dùng thư viện chuẩn. Bản dưới chạy với LLM giả để bạn kiểm script trước; khi chạy thật, thay 4 hàm trong khung "THAY Ở ĐÂY" bằng hàm của dự án.

```python
# profile_project.py — đo thời gian từng bước của pipeline, ghi runs/<run_id>/timing.csv
# Python thuần (chỉ thư viện chuẩn). Mặc định chạy với LLM GIẢ để kiểm tra script;
# khi dùng thật, thay 4 hàm trong mục "THAY Ở ĐÂY" bằng hàm của dự án bạn.
import argparse, csv, json, math, os, statistics, time

# ---------- THAY Ở ĐÂY: 4 bước của pipeline ----------
KHO = [
    "Nghỉ phép năm: nhân viên chính thức có 12 ngày nghỉ phép mỗi năm.",
    "Làm thêm giờ: phải được trưởng nhóm duyệt trước bằng email.",
    "Công tác phí: nộp hoá đơn trong vòng 7 ngày sau chuyến đi.",
    "Máy tính cấp cho nhân viên phải khoá màn hình khi rời bàn.",
] * 50                                       # 200 chunk giả

def truy_xuat(cau_hoi, k=4):                 # đề 1: BM25/embedding; đề 3: tool đọc file
    q = set(cau_hoi.lower().split())
    diem = [(len(q & set(c.lower().split())), i) for i, c in enumerate(KHO)]
    return [KHO[i] for _, i in sorted(diem, reverse=True)[:k]]

def tao_prompt(cau_hoi, chunks):
    ctx = "\n".join(f"[{i+1}] {c}" for i, c in enumerate(chunks))
    return f"Chỉ dùng ngữ cảnh.\n{ctx}\nCâu hỏi: {cau_hoi}\nTrả lời:"

def sinh(prompt, max_tokens=150):            # LLM GIẢ: ngủ theo số token, tốc độ GIẢ ĐỊNH
    n_in = len(prompt.split())               # đếm từ thay cho token (chỉ để thử)
    PREFILL_TPS, DECODE_TPS = 2000.0, 40.0   # giả định, KHÔNG phải số đo
    n_out = max_tokens // 3
    time.sleep(n_in / PREFILL_TPS + n_out / DECODE_TPS)
    return "Theo [1], 12 ngày.", n_in, n_out

def cham(tra_loi, dap_an):                   # auto_grade / judge / so nhãn
    return int(dap_an.lower() in tra_loi.lower())
# ------------------------------------------------------

def phan_vi(xs, p):
    xs = sorted(xs); i = (len(xs) - 1) * p
    lo, hi = math.floor(i), math.ceil(i)
    return xs[lo] + (xs[hi] - xs[lo]) * (i - lo)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run_id", default="v0_profile")
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--k", type=int, default=4)
    a = ap.parse_args()
    bo_test = [{"id": f"q{i:03d}", "q": "Nhân viên có bao nhiêu ngày nghỉ phép năm?",
                "a": "12 ngày"} for i in range(a.n)]
    out = os.path.join("runs", a.run_id); os.makedirs(out, exist_ok=True)
    rows = []
    for ex in bo_test:
        t = {}
        t0 = time.perf_counter(); chunks = truy_xuat(ex["q"], a.k); t["truy_xuat"] = time.perf_counter() - t0
        t0 = time.perf_counter(); prompt = tao_prompt(ex["q"], chunks); t["prompt"] = time.perf_counter() - t0
        t0 = time.perf_counter(); tl, n_in, n_out = sinh(prompt); t["sinh"] = time.perf_counter() - t0
        t0 = time.perf_counter(); ok = cham(tl, ex["a"]); t["cham"] = time.perf_counter() - t0
        rows.append({"id": ex["id"], **{b: round(s, 6) for b, s in t.items()},
                     "tong": round(sum(t.values()), 6), "tok_vao": n_in, "tok_ra": n_out, "dung": ok})
    with open(os.path.join(out, "timing.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    tong = sum(r["tong"] for r in rows)
    print(f"{len(rows)} câu, tổng {tong:.2f} s -> {out}/timing.csv")
    print(f"{'buoc':10s} {'tong_s':>8s} {'%':>6s} {'p50_ms':>8s} {'p95_ms':>8s}")
    for b in ["truy_xuat", "prompt", "sinh", "cham"]:
        xs = [r[b] for r in rows]
        print(f"{b:10s} {sum(xs):8.3f} {100*sum(xs)/tong:6.1f} {1e3*phan_vi(xs,.5):8.2f} {1e3*phan_vi(xs,.95):8.2f}")
    print(f"token vào TB {statistics.mean(r['tok_vao'] for r in rows):.0f}, "
          f"token ra TB {statistics.mean(r['tok_ra'] for r in rows):.0f}, đúng {sum(r['dung'] for r in rows)}/{len(rows)}")

if __name__ == "__main__":
    main()
```

**Đã chạy thử** (Linux, Python 3.13, LLM giả) hai lần: `python profile_project.py --n 10` rồi `python profile_project.py --n 10 --k 8 --run_id v0_profile_k8`. Output thật:

```text
10 câu, tổng 12.89 s -> runs/v0_profile/timing.csv
buoc         tong_s      %   p50_ms   p95_ms
truy_xuat     0.006    0.0     0.61     0.74
prompt        0.000    0.0     0.02     0.03
sinh         12.887  100.0  1288.68  1288.80
cham          0.000    0.0     0.01     0.01
token vào TB 77, token ra TB 50, đúng 10/10
10 câu, tổng 13.19 s -> runs/v0_profile_k8/timing.csv
...
sinh         13.187  100.0  1318.73  1318.76
token vào TB 137, token ra TB 50, đúng 10/10
```

Đây là số của LLM giả có tốc độ đặt sẵn, không phải số của Qwen. Nó chỉ cho thấy script hoạt động: k = 8 làm token vào tăng từ 77 lên 137 và bước sinh dài thêm khoảng 30 ms mỗi câu, vì phần prefill tăng còn phần decode giữ nguyên.

**Thay bằng hàm thật.**

- Đề 1: `truy_xuat` gọi hàm truy xuất của `retrieve.py`; `sinh` gọi server LLM; `cham` gọi `auto_grade`. Nếu judge là LLM, bước chấm sẽ không còn gần 0.
- Đề 2: không có truy xuất, cho `truy_xuat` trả `[]`. Chạy một lần với model local, một lần với `predict_api.py`, ghi hai `run_id`.
- Đề 3: mỗi vòng agent là một lần `sinh`. Thêm cột `so_vong` và cộng thời gian mọi vòng của một tác vụ vào cột `sinh`.
- Lấy số token thật thay cho đếm từ. llama-server trả về object `timings` có `prompt_n`, `cache_n`, `prompt_ms`, `predicted_n`, `predicted_ms` ([README llama-server](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md)). Ghi `prompt_ms` và `predicted_ms` vào hai cột riêng để tách prefill với decode.

**Cách đọc.** Nhìn cột `%` trước. Bước nào chiếm trên một nửa tổng thời gian thì tra bảng ở mục tiếp theo cho bước đó; các bước dưới 5% thì đừng tối ưu.

### Triệu chứng → nút thắt → cách xử lý

Tìm dòng khớp với `timing.csv` hoặc thông báo lỗi của bạn, thử cách ở cột máy mình, rồi chạy lại `profile_project.py` với `run_id` mới. Quy tắc "mỗi vòng một thay đổi" áp dụng cả ở đây.

| Triệu chứng | Đề | Nút thắt | Mac M3 (16 GB, MLX hoặc Ollama) | RTX 5060 (8 GB, CUDA) |
| --- | --- | --- | --- | --- |
| OOM khi QLoRA hoặc LoRA | 1 (vòng LoRA), 2 | Activation tăng theo batch × `max_length`; trọng số 4 bit chỉ là phần nhỏ | `mlx_lm.lora`: giảm batch, giảm độ dài chuỗi; model > 1,5B thì chuyển sang PC | Batch 1 + gradient accumulation, bật gradient checkpointing, `max_length` 256 như Lab 10 (tuần 11, tuần 13) |
| Decode chậm: tok/s thấp xa trần | Cả ba | Đọc trọng số từ bộ nhớ mỗi token | So với trần 115 tok/s (MLX 4 bit, 1,5B). Dùng bản 4 bit; đóng app khác để không bị swap | So với trần 453 tok/s (Q4\_K\_M, 1,5B). `ollama ps` phải ghi 100% GPU; thấp hơn thì một phần lớp đang chạy CPU |
| Prefill dài: `prompt_ms` lớn, `tok_vao` hàng nghìn | 1 | RAG nhồi nhiều chunk; prefill tỉ lệ với token vào | Giảm k, dùng reranker lấy top-4 thay vì đưa top-8; chunk ngắn hơn. GPU của M3 ít lõi hơn nên prefill là chỗ Mac thua rõ nhất | Như bên trái; thêm: đặt phần cố định của prompt lên đầu để llama-server dùng lại KV (mục Cache bên dưới) |
| Prompt bị cắt im lặng, model "quên" chunk đầu | 1, 3 | Ollama mặc định ngữ cảnh 4.096 token ([FAQ Ollama](https://docs.ollama.com/faq)) | Tăng `num_ctx` (tuần 13). Mỗi 1.000 token thêm ≈ 28 MB KV với Qwen2.5-1.5B | Như bên trái |
| Hết bộ nhớ khi tăng `num_ctx` hoặc chạy song song | 1, 3 | KV cache: RAM cần tăng theo `OLLAMA_NUM_PARALLEL` × `OLLAMA_CONTEXT_LENGTH` ([FAQ Ollama](https://docs.ollama.com/faq)) | Giữ `OLLAMA_NUM_PARALLEL` = 1 (mặc định); chỉ tăng ngữ cảnh đến mức `tok_vao` lớn nhất cần | Như bên trái; có thể lượng tử hoá KV bằng `OLLAMA_KV_CACHE_TYPE` khi bật Flash Attention, mặc định `f16`. FAQ cảnh báo model như Qwen2 có thể mất chính xác nhiều hơn: đo lại câu đúng |
| Lần gọi đầu chậm hơn hẳn, hoặc chậm lại sau một lúc nghỉ | Cả ba | Model bị nạp lại từ đĩa; Ollama mặc định giữ model 5 phút | Đặt `keep_alive` (mục Cache). Luôn bỏ câu đầu hoặc chạy một câu khởi động trước khi đo p95 | Như bên trái |
| Embedding chậm: bước `truy_xuat` hoặc lập chỉ mục chiếm nhiều phút | 1 | Model embedding chạy CPU, từng câu một, và embed lại cả kho mỗi lần chạy | Chạy trên GPU Apple (`device="mps"` trong PyTorch); embed theo batch; cache embedding theo khoá (mục Cache) | `device="cuda"`; batch; cache embedding. Kho đã embed thì lưu `data/emb.npy` một lần, chỉ embed lại khi đổi chunk hoặc model |
| Bước `cham` gần bằng bước `sinh` | 1 | LLM-as-judge sinh thêm một lần cho mỗi câu | Cache trả lời của judge; cho judge trả điểm ngắn thay vì giải thích dài | Như bên trái |
| Agent tốn nhiều vòng gọi, `so_vong` hay chạm `max_buoc` | 3 | Mỗi vòng prefill lại toàn bộ lịch sử, nên vòng sau đắt hơn vòng trước | Luật dừng "cùng tool, cùng tham số hai lần", viết lại `description`, chỉ mở tool cần (bảng nhóm tool ở trên); cắt kết quả tool dài trước khi đưa lại model | Như bên trái; thêm: lịch sử agent chỉ nối thêm ở cuối nên `cache_prompt` của llama-server dùng lại được phần đầu |
| Đề 2: token vào gấp hàng trăm lần token ra | 2 | Prompt few-shot dài, đáp án chỉ một nhãn | Bớt ví dụ few-shot; sau LoRA thì bỏ hẳn few-shot và đo lại | Như bên trái |

Khi một dòng sửa được tốc độ, kiểm lại số câu đúng bằng `compare_runs.py`. Giảm k, bớt few-shot, lượng tử hoá KV đều có thể làm sai thêm câu.

### Tính tay chi phí

Chi phí của một lần đánh giá có ba phần: giờ máy, điện, và tiền API nếu có. Các số dưới đây là **giả định** để minh hoạ cách tính; trong báo cáo, thay bằng số trong `timing.csv` của bạn.

**(a) Token và giờ chạy.**

```latex
t_{\text{câu}} = \frac{n_{\text{vào}}}{v_{\text{prefill}}} + \frac{n_{\text{ra}}}{v_{\text{decode}}}, \qquad T = N_{\text{câu}} \times t_{\text{câu}}
```

Ví dụ đề 1, giả định n\_vào = 1.000 token (câu hỏi + 4 chunk), n\_ra = 150 token, v\_prefill = 1.000 tok/s, v\_decode = 40 tok/s (giả định của tuần 18):

1. t\_câu = 1.000 / 1.000 + 150 / 40 = 1 + 3,75 = 4,75 giây.
2. T = 50 × 4,75 = 237,5 giây ≈ 4 phút, chưa tính judge.
3. Nếu tăng k lên 8 làm n\_vào thành 2.000, t\_câu = 2 + 3,75 = 5,75 giây, tăng 21%. Phần decode không đổi.

Bảng để điền từ `timing.csv` (trung bình cột `tok_vao`, `tok_ra`, tổng cột `tong`):

| Đề | Số câu / tác vụ | Token vào TB | Token ra TB | Giây / câu | Tổng giờ |
| --- | --- | --- | --- | --- | --- |
| 1 | 50 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 2 | 200 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 3 | 20 × 3 lần | \_\_\_ (mỗi vòng) | \_\_\_ | \_\_\_ | \_\_\_ |

**(b) Điện năng, là ước lượng.** E (kWh) = P (W) × T (giờ) / 1.000. Ví dụ giả định cả PC kéo P = 200 W trong 237,5 giây = 0,066 giờ: E = 200 × 0,066 / 1.000 ≈ 0,013 kWh. Tiền điện = E × giá điện nhà bạn (\_\_\_ đồng/kWh, xem hoá đơn).

- P lấy từ đo đạc, không từ thông số quảng cáo. RTX 5060: `nvidia-smi --query-gpu=power.draw --format=csv -l 1` trong lúc chạy, lấy trung bình. Mac: `sudo powermetrics --samplers cpu_power,gpu_power`.
- Hai lệnh trên chỉ đo chip, không đo cả máy. Ghi rõ trong báo cáo "ước lượng, chỉ tính GPU" hoặc "ước lượng, cả máy đo bằng ổ cắm có đồng hồ". Không đo được thì chỉ ghi giờ máy, như quy tắc ở tuần 18.

**(c) Đề 2: model local so với API.** Tiền API = (token vào / 10⁶) × giá vào + (token ra / 10⁶) × giá ra. Dùng giả định của tuần 18: mỗi câu 400 token vào, 5 token ra, nên 1.000 câu = 0,4 triệu token vào và 0,005 triệu token ra.

| Model API | Giá vào (USD / 1 triệu token) | Giá ra (USD / 1 triệu token) | 1.000 câu (USD) |
| --- | --- | --- | --- |
| [gpt-6-luna](https://developers.openai.com/api/docs/pricing) | 0,10 | 0,50 | 0,4 × 0,10 + 0,005 × 0,50 = 0,0425 |
| [gpt-6.1-terra](https://developers.openai.com/api/docs/pricing) | 1,00 | 5,00 | 0,4 × 1,00 + 0,005 × 5,00 = 0,425 |
| API bạn chọn: \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |

Giá lấy từ trang giá chính thức của OpenAI ngày 4/11/2026, bậc Standard. Giá đổi thường xuyên: mở lại trang vào ngày chạy và ghi ngày đó. Nhà cung cấp khác thì điền dòng cuối từ trang giá của họ.

Cả hai dòng đều cho thấy 94% tiền nằm ở token vào (0,04 / 0,0425 và 0,4 / 0,425). Muốn rẻ hơn thì rút prompt trước. Phía local, ghi cùng bảng: giờ máy cho 1.000 câu, VRAM đỉnh, kWh ước lượng. Báo cáo đặt ba thứ cạnh nhau: macro-F1, p95 độ trễ, chi phí cho 1.000 câu. Tiền không phải tiêu chí duy nhất: dữ liệu nội bộ gửi ra API là một rủi ro riêng.

### Cache kết quả

Cache là lưu kết quả của một phép tính đắt để lần sau không tính lại. Trong dự án có ba chỗ đáng cache: embedding của kho, câu trả lời của judge, và phần đầu chung của prompt.

**Quy tắc khoá.** Khoá phải chứa mọi thứ làm kết quả thay đổi: tên model, phiên bản prompt, temperature, văn bản đầu vào. Thiếu một thứ thì đổi thứ đó xong vẫn lấy nhầm kết quả cũ, và vòng cải tiến trông như không có tác dụng.

```python
# cache_kq.py — cache embedding và cache câu trả lời của judge, Python thuần
# Khoá = sha256 của MỌI thứ ảnh hưởng tới kết quả: tên model + tham số + văn bản.
import hashlib, json, os, time

def khoa(*phan):
    return hashlib.sha256("\x1f".join(map(str, phan)).encode("utf-8")).hexdigest()

class CacheJsonl:
    """Mỗi dòng {"k": khoá, "v": giá trị}. Chỉ ghi thêm, nạp lại khi khởi động."""
    def __init__(self, duong_dan):
        self.p, self.d, self.hit, self.miss = duong_dan, {}, 0, 0
        if os.path.exists(duong_dan):
            for dong in open(duong_dan, encoding="utf-8"):
                r = json.loads(dong); self.d[r["k"]] = r["v"]
    def lay_hoac_tinh(self, k, ham):
        if k in self.d:
            self.hit += 1; return self.d[k]
        self.miss += 1; v = ham()
        self.d[k] = v
        os.makedirs(os.path.dirname(self.p) or ".", exist_ok=True)
        with open(self.p, "a", encoding="utf-8") as f:
            f.write(json.dumps({"k": k, "v": v}, ensure_ascii=False) + "\n")
        return v

# ---- thử với embedding GIẢ và judge GIẢ ----
def embed_gia(text):                          # thay bằng gọi model embedding thật
    time.sleep(0.01); return [len(text) % 7, text.count(" ")]
def judge_gia(prompt):                        # thay bằng gọi LLM chấm thật
    time.sleep(0.05); return {"diem": 1}

if __name__ == "__main__":
    EMB_MODEL, JUDGE_MODEL, JUDGE_PROMPT_V = "embed-gia@v1", "judge-gia@v1", "p1"
    chunks = [f"chunk số {i}" for i in range(100)]
    for lan in (1, 2):
        ce = CacheJsonl("cache/emb.jsonl"); cj = CacheJsonl("cache/judge.jsonl")
        t0 = time.perf_counter()
        for c in chunks:
            ce.lay_hoac_tinh(khoa(EMB_MODEL, c), lambda: embed_gia(c))
        for i in range(20):
            p = f"Câu {i}. Đáp án chuẩn: X. Trả lời: X"
            cj.lay_hoac_tinh(khoa(JUDGE_MODEL, JUDGE_PROMPT_V, 0.0, p), lambda: judge_gia(p))
        print(f"lần {lan}: {time.perf_counter()-t0:.2f} s | emb hit {ce.hit} miss {ce.miss} | judge hit {cj.hit} miss {cj.miss}")
```

Output thật (Linux, Python 3.13, xóa thư mục `cache/` trước khi chạy):

```text
lần 1: 2.04 s | emb hit 0 miss 100 | judge hit 0 miss 20
lần 2: 0.00 s | emb hit 100 miss 0 | judge hit 20 miss 0
```

Lần 2 không gọi model nào. 2,04 giây là thời gian ngủ của hàm giả (100 × 0,01 + 20 × 0,05 = 2 giây), không phải số đo model thật.

**Cache embedding (đề 1).** Khoá = tên model embedding + nội dung chunk. Đổi cỡ chunk hay độ chồng lấn thì chỉ chunk mới bị miss; chunk giữ nguyên văn bản vẫn hit. Với kho lớn, lưu vector vào `.npy` và chỉ để khoá trong JSONL, vì JSON lưu số thực dưới dạng chữ rất tốn chỗ.

**Cache judge (đề 1, đề 3).** Khoá = model judge + phiên bản prompt chấm + temperature + câu hỏi, đáp án chuẩn và câu trả lời. Hai vòng sinh ra cùng một câu trả lời thì chỉ chấm một lần. Sửa prompt chấm thì tăng `JUDGE_PROMPT_V` để mọi câu được chấm lại. Không cache câu trả lời của model đang được cải tiến: mỗi vòng phải sinh lại thì mới đo được thay đổi.

**Prompt caching ở backend.** Đây là cache KV của phần đầu prompt, nằm trong server chứ không trong code của bạn.

| Backend | Có gì | Mặc định | Dùng trong dự án |
| --- | --- | --- | --- |
| [llama-server](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) | `cache_prompt`: dùng lại KV cache của request trước, chỉ xử lý phần cuối khác nhau. `--cache-reuse N` (mặc định 0, tắt) thử dùng lại cả đoạn không nằm ở đầu. `--slot-save-path` lưu KV ra file | `cache_prompt` = `true` | Đặt phần cố định lên đầu: hướng dẫn, ví dụ few-shot (đề 2), mô tả tool (đề 3). Phần đổi theo câu (chunk, câu hỏi) đặt cuối. Kiểm bằng `timings.cache_n`: số token prompt lấy từ cache |
| [Ollama](https://docs.ollama.com/faq) | `keep_alive`: thời gian giữ **model** trong bộ nhớ, nhận chuỗi như `"10m"`, số giây, số âm (giữ mãi) hoặc `0` (giải phóng ngay). Biến môi trường `OLLAMA_KEEP_ALIVE` đặt chung; tham số trong request thắng biến môi trường | 5 phút | Đặt `"keep_alive": "30m"` khi chạy cả bộ đánh giá để không nạp lại model giữa chừng. Đây không phải prompt caching. FAQ của Ollama không mô tả cách bật tắt cache tiền tố prompt, nên cần đo phần này thì dùng llama-server |
| API (đề 2) | Giá "cached input" thấp hơn giá vào thường, ví dụ 0,01 so với 0,10 USD / 1 triệu token cho gpt-6-luna ([trang giá](https://developers.openai.com/api/docs/pricing)) | Theo nhà cung cấp | Prompt có phần đầu giống nhau giữa các câu thì mới có cơ hội được tính giá cached. Điều kiện cụ thể xem tài liệu của nhà cung cấp; tính tiền theo số token cached mà API trả về, không tự giả định |

README của llama-server cảnh báo: tuỳ backend, logits khi xử lý prompt và khi sinh token không chắc giống nhau từng bit, nên bật `cache_prompt` có thể cho kết quả không tất định. Nếu hai lần chạy cùng config với temperature 0 ra khác nhau vài câu, đây là một nguyên nhân cần kiểm. So hai vòng thì giữ cùng một thiết lập `cache_prompt` cho cả hai.

### Hiểu lầm thường gặp

- "Tối ưu chỗ mình đoán là chậm." Trước khi sửa, `timing.csv` phải cho thấy bước đó chiếm phần lớn thời gian. Làm BM25 nhanh gấp 10 lần vô ích khi nó chỉ chiếm 0,05% tổng.
- "tok/s cao hơn thì mỗi câu nhanh hơn." tok/s decode không tính prefill. Đề 1 với prompt dài có thể mất nhiều thời gian ở prefill hơn ở decode; xem `prompt_ms` và `predicted_ms` riêng.
- "Đo được 500 tok/s trên RTX 5060 với Qwen2.5-1.5B Q4\_K\_M." Trần là 453 tok/s (tuần 13). Số đo vượt trần nghĩa là đang đọc nhầm dòng, thường là tốc độ prefill.
- "`keep_alive` là prompt caching." `keep_alive` chỉ giữ model trong bộ nhớ để khỏi nạp lại. Prompt caching là dùng lại KV của phần đầu prompt, như `cache_prompt` của llama-server.
- "Cache càng nhiều càng tốt." Cache câu trả lời của model đang cải tiến khiến vòng mới trả về kết quả cũ. Khoá thiếu tên model hay phiên bản prompt cũng gây lỗi y như vậy mà không báo gì.
- "Model local là miễn phí." Nó tốn giờ máy, điện và giờ người. Ghi giờ máy và kWh ước lượng cạnh tiền API, không ghi "0 đồng".
- "API rẻ vì giá ra cao hơn giá vào nên cứ rút ngắn câu trả lời." Với đề 2, 94% tiền nằm ở token vào (ví dụ ở trên). Rút prompt mới giảm tiền đáng kể.
- "Lượng tử hoá KV hay giảm k chỉ ảnh hưởng tốc độ." Chúng có thể làm sai thêm câu. Mỗi thay đổi tối ưu là một vòng riêng, được so bằng `compare_runs.py` như mọi vòng khác.

Nguồn (README và FAQ: bản ngày 30/10/2026; trang giá: mở ngày 4/11/2026): [README llama-server](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) (`cache_prompt`, `--cache-reuse`, `--slot-save-path`, `timings`) · [FAQ Ollama](https://docs.ollama.com/faq) (`keep_alive`, ngữ cảnh 4.096 token, `OLLAMA_NUM_PARALLEL`, `OLLAMA_KV_CACHE_TYPE`) · [Trang giá API OpenAI](https://developers.openai.com/api/docs/pricing). Số của hai script là số chạy với LLM giả; các tốc độ, công suất còn lại là giả định đã ghi tại chỗ.

## Nhật ký thí nghiệm: mẫu bảng và cách ghi

Mỗi vòng của tuần 19 để lại đúng một dòng trong `EXPERIMENTS.md` và một file `runs/<run_id>/meta.json`. Dòng đó được ghi bằng `log_run.py` ngay khi vòng kết thúc, kể cả khi vòng đó thất bại.

**Vì sao cần.** Nhật ký có hai việc. Thứ nhất là tái lập: ba tuần sau, bạn hoặc người hướng dẫn phải dựng lại được đúng phiên bản cho ra 37/50. Muốn vậy cần biết commit nào, config nào, bộ test có hash nào. Thứ hai là có số cho `REPORT` ở tuần 20: bảng kết quả, bảng ablation, và câu "vòng 2 bị bác bỏ" đều chép từ nhật ký, không viết lại theo trí nhớ.

**Trực giác.** Giống sổ nhật ký phòng thí nghiệm hóa: ghi bằng bút bi, đánh số trang, không xé trang. Ghi sai thì gạch một đường và ghi dòng mới bên dưới, để người sau vẫn đọc được cái sai.

**Hai file, hai việc.** `PROPOSAL.md` (tuần 18) ghi kế hoạch và các lần đổi đề cương. `EXPERIMENTS.md` ghi những gì đã chạy. Đổi ngưỡng thành công hay sửa một câu `nhan_sai` thì ghi vào cả hai: lý do ở bảng ghi thay đổi của `PROPOSAL.md`, và một dòng trong nhật ký.

### Mẫu EXPERIMENTS.md

File có hai phần. Bảng tổng hợp ở trên, mỗi vòng một dòng, để đọc lướt cả dự án. Phần chi tiết ở dưới, mỗi vòng một mục, để giải thích quyết định. Chép mẫu này vào `ai-roadmap/project/EXPERIMENTS.md`:

```markdown
# EXPERIMENTS.md — nhật ký thí nghiệm

Bộ đánh giá: ___ (eval-v1), sha256 ___. Không sửa dòng cũ; sai thì thêm dòng mới ghi "sửa dòng <run_id>".

## Bảng tổng hợp

| run_id | Ngày | Giả thuyết | Thay đổi duy nhất | Commit / config | Dev | Test | p so với vòng tốt nhất | Quyết định | Ghi chú |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |

## Chi tiết từng vòng

### <run_id> — <thay đổi>

- Giả thuyết (chép từ dòng viết TRƯỚC khi chạy): Nếu ___ thì ___ sẽ ___, vì ___. Giữ nếu: ___
- Lệnh: `___`
- Commit / config: ___; bộ đánh giá sha256 ___
- Kết quả: dev ___, test ___; p ___ (b = ___, c = ___, so với ___)
- Câu bị hỏng đi (đọc lại từng câu): ___
- Quyết định: Giữ / Bỏ. Vì sao: ___
- Bài học cho vòng sau: ___
```

Ý nghĩa từng cột:

| Cột | Ghi gì | Lấy từ đâu |
| --- | --- | --- |
| run\_id | Tên thư mục trong `runs/`, ví dụ `v3_rerank`. Không dùng lại tên cũ | Bạn đặt |
| Ngày | Ngày chạy | `log_run.py` tự ghi |
| Giả thuyết | Dòng "Nếu… thì… vì…" theo mẫu một dòng ở trên, viết trước khi chạy | Chép từ mục chi tiết |
| Thay đổi duy nhất | Đúng một thứ khác vòng tốt nhất. Viết được hai thứ là vòng sai luật | Bạn ghi |
| Commit / config | 7 ký tự commit (`+bẩn` nếu còn file chưa commit) và 8 ký tự đầu hash của file config | `log_run.py` tự ghi |
| Dev | Số câu đúng trên tập dev (đề 1: 10 câu) | `scores.csv`, lọc theo `split` |
| Test | Số câu đúng trên tập test (đề 1: 50 câu). Chạy một lần, sau khi đã chốt thay đổi của vòng | `scores.csv`, lọc theo `split` |
| p so với vòng tốt nhất | p McNemar trên tập test, kèm b, c và tên vòng được so | `log_run.py` tự tính, giống `compare_runs.py` |
| Quyết định | `Mốc`, `Giữ` hoặc `Bỏ`, theo ngưỡng "Giữ nếu" đã ghi trước | Bạn ghi |
| Ghi chú | Độ trễ p95, cảnh báo hash, tham chiếu dòng cũ nếu đây là dòng sửa | Bạn ghi và `log_run.py` thêm cảnh báo |

Đề 2 thay cột Dev, Test bằng macro-F1 trên 200 câu valid và 200 câu test. Đề 3 ghi số lần hoàn thành trên tổng (ví dụ 47/60) và số injection lọt. `log_run.py` chỉ đếm cột `correct`, nên với hai đề này hãy chạy `eval_project.py` trước: nó ghi `metrics.json`, và `log_run.py` chép nguyên file đó vào `meta.json`.

### Ví dụ điền sẵn: đề 1, ba vòng

Bảng dưới ghi lại đúng ba vòng của mục "Ví dụ đầy đủ: đề 1" ở trên. Đó là số minh họa, không chép vào báo cáo. Ví dụ gốc không có ngày, commit, số dev hay độ trễ p95, nên các ô đó để `___`; khi chạy thật, `log_run.py` tự điền ngày, commit, config và dev. p của cả hai vòng đều so với `v1_hybrid`, vì vòng 2 bị bỏ nên `v1_hybrid` vẫn là vòng tốt nhất khi chạy vòng 3.

| run\_id | Ngày | Giả thuyết | Thay đổi duy nhất | Commit / config | Dev | Test | p so với vòng tốt nhất | Quyết định | Ghi chú |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| v1\_hybrid | \_\_\_ | \_\_\_ (ví dụ gốc không ghi) | Hybrid RRF, top-4 | \_\_\_ | \_\_\_/10 | 32/50 | — | Mốc | 18 câu sai: `truy_xuat_truot` 8, `chunk_cat_ngang` 4, `tra_loi_ngoai_ngu_canh` 3, `sai_dinh_dang` 2, `cau_hoi_mo_ho` 1 |
| v2\_k8 | \_\_\_ | Nếu tăng k từ 4 lên 8 thì đúng tăng 2–4 câu, vì 4 câu `truy_xuat_truot` có chunk đúng ở hạng 5–8 | k = 4 lên 8 | \_\_\_ | \_\_\_/10 | 33/50 | 1,0 (b = 2, c = 3, so `v1_hybrid`) | Bỏ | Giả thuyết bị bác bỏ: recall@8 phủ đủ 4 câu, nhưng 2 câu hỏng vì model trích chunk thừa. Đặt lại k = 4 |
| v3\_rerank | \_\_\_ | Nếu thêm reranker top-20 lên top-4 thì đúng tăng 4–6 câu, vì 6 câu có chunk đúng ở hạng 5–20 | Reranker top-20 lên top-4 | \_\_\_ | \_\_\_/10 | 37/50 | 0,125 (b = 1, c = 6, so `v1_hybrid`) | Giữ | Đạt ngưỡng +4 câu ghi trước. Chưa đủ chắc ở mức 0,05. p95: \_\_\_ |

Mục chi tiết của vòng 2, vòng có nhiều bài học nhất:

```markdown
### v2_k8 — k = 4 lên 8

- Giả thuyết (viết trước khi chạy): Nếu tăng k từ 4 lên 8, thì số câu đúng sẽ tăng 2–4 câu, vì 4 câu truy_xuat_truot có chunk đúng ở hạng 5–8.
  Đo bằng: 50 câu test, auto_grade.py + recall@8. Giữ nếu: +2 câu trở lên, hỏng không quá 1 câu cũ, p95 tăng ≤ 1 giây.
- Lệnh: python run_baseline.py configs/v2_k8.json
- Commit / config: ___; bộ đánh giá sha256 ___ (phải trùng dòng "Bộ test" ở PROPOSAL.md mục 5)
- Kết quả: test 33/50 (v1_hybrid 32/50); recall@8 phủ đủ 4 câu; p McNemar 1,0 (b = 2, c = 3)
- Câu bị hỏng đi: 2 câu, model trích một chunk thừa và trả lời theo nó
- Quyết định: Bỏ. +1 câu, dưới ngưỡng +2, và hỏng 2 câu cũ (ngưỡng là 1). Đặt lại k = 4.
- Bài học cho vòng sau: với model 1,5B, chunk phải ít mà đúng; cần xếp lại thứ tự (reranker), không phải đưa thêm.
```

Vòng 2 là vòng "thất bại", nhưng chính dòng của nó giải thích vì sao vòng 3 chọn reranker. Thiếu dòng đó thì REPORT chỉ còn "thêm reranker, tăng 5 câu", và người đọc không biết bạn chọn nó theo bằng chứng hay theo may. Cuối tuần, các lần chạy ablation (ví dụ "bỏ reranker") cũng là vòng, mỗi lần một dòng với run\_id riêng.

### log\_run.py: ghi tự động

Gõ tay commit, hash và số câu đúng là chỗ dễ sai nhất của nhật ký. `log_run.py` đọc chúng từ file và ghi một lần. Script chỉ dùng thư viện chuẩn của Python, chạy trên CPU. Nó đọc `runs/<run_id>/scores.csv` (hai cột `id,correct`, mọi dòng cả dev lẫn test, như `run_baseline.py` ghi) và tách dev/test theo trường `split` của file đánh giá (đề 3: bỏ hậu tố \_lan\<lần> của id trước khi tra). Sau đó nó làm bốn việc:

1. Ghi `runs/<run_id>/meta.json`: nội dung config và hash của nó, git commit (nếu thư mục là repo git), hash SHA-256 của bộ đánh giá, số đúng dev/test, `metrics.json` của `eval_project.py` nếu có, kết quả so với vòng tốt nhất, và lệnh đã gõ.
2. So hash bộ đánh giá với `PROPOSAL.md`. Nếu chuỗi hash không có trong file (cùng cách `check_week18.py` kiểm), nó in cảnh báo và ghi cảnh báo vào cột Ghi chú.
3. Tính b, c và p McNemar trên tập test so với `--so-voi`, theo đúng công thức của `compare_runs.py`, và liệt kê id các câu bị hỏng đi.
4. Chèn một dòng xuống cuối bảng tổng hợp và thêm một mục chi tiết cuối file. Nếu run\_id đã có `meta.json` hoặc đã có dòng, nó dừng: không ghi đè, không sửa dòng cũ.

```python
# log_run.py — ghi một vòng thí nghiệm: runs/<run_id>/meta.json + một dòng mới trong EXPERIMENTS.md
# Chỉ dùng thư viện chuẩn của Python. Gọi MỘT lần cho mỗi vòng, sau khi đã chốt thay đổi và chạy xong.
#   python log_run.py runs/v3_rerank --config configs/v3.json --eval data/eval_set.jsonl \
#       --gia-thuyet "Nếu thêm reranker ... thì đúng tăng 4–6 câu ..." --thay-doi "Reranker top-20 lên top-4" \
#       --so-voi runs/v1_hybrid --quyet-dinh Giữ --ghi-chu "p95 +0,4 s"
#   python log_run.py --demo        # dữ liệu GIẢ trong thư mục demo_log/, để kiểm code
# Đọc: runs/<run_id>/scores.csv (id,correct — mọi dòng, cả dev lẫn test, như run_baseline.py ghi)
#      file đánh giá (trường "split": dev/test; thiếu thì coi là test), file config, PROPOSAL.md nếu có
# Ghi: runs/<run_id>/meta.json (không ghi đè), thêm 1 dòng vào bảng tổng hợp + 1 khung chi tiết vào EXPERIMENTS.md
import argparse
import csv
import datetime
import hashlib
import json
import pathlib
import re
import subprocess
import sys
from math import comb

DAU_BANG = "## Bảng tổng hợp"
COT = ["run_id", "Ngày", "Giả thuyết", "Thay đổi duy nhất", "Commit / config", "Dev", "Test",
       "p so với vòng tốt nhất", "Quyết định", "Ghi chú"]
MAU_FILE = f"""# EXPERIMENTS.md — nhật ký thí nghiệm

Bộ đánh giá: ___ (eval-v1), sha256 ___. Không sửa dòng cũ; sai thì thêm dòng mới ghi "sửa dòng <run_id>".

{DAU_BANG}

| {' | '.join(COT)} |
| {' | '.join('---' for _ in COT)} |

## Chi tiết từng vòng
"""


def sha256(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def git_hash(goc):
    """Commit hiện tại; thêm '+bẩn' nếu còn thay đổi chưa commit. Không có git thì trả None."""
    try:
        h = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=goc, capture_output=True,
                           text=True, check=True).stdout.strip()
        ban = subprocess.run(["git", "status", "--porcelain"], cwd=goc, capture_output=True,
                             text=True, check=True).stdout.strip()
        return h + ("+bẩn" if ban else "")
    except (OSError, subprocess.CalledProcessError):
        return None


def doc_diem(run_dir):
    with open(pathlib.Path(run_dir) / "scores.csv", newline="", encoding="utf-8") as f:
        return {r["id"]: int(r["correct"]) for r in csv.DictReader(f)}


def doc_split(eval_path):
    S = {}
    for line in open(eval_path, encoding="utf-8"):
        if line.strip():
            e = json.loads(line)
            S[e["id"]] = e.get("split", "test")
    return S


def tac_vu(pid):
    """Đề 3: run_baseline.py ghi id dạng t01_lan1; bỏ hậu tố _lan<lần> để tra split."""
    return re.sub(r"_lan\d+$", "", pid)


def mcnemar_exact(b, c):  # giống compare_runs.py
    n = b + c
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def so_cap(cu, moi, ids):
    b = sum(cu[i] == 1 and moi[i] == 0 for i in ids)
    c = sum(cu[i] == 0 and moi[i] == 1 for i in ids)
    return b, c, mcnemar_exact(b, c)


def o(s):
    """Một ô bảng Markdown: một dòng, không có dấu |."""
    return " ".join(str(s).split()).replace("|", "/")


def them_dong(exp_path, dong, chi_tiet):
    p = pathlib.Path(exp_path)
    text = p.read_text(encoding="utf-8") if p.exists() else MAU_FILE
    lines = text.splitlines()
    i = lines.index(DAU_BANG)  # thiếu tiêu đề bảng thì dừng: không đoán chỗ ghi
    j = i + 1
    while j < len(lines) and not lines[j].startswith("|"):
        j += 1
    while j < len(lines) and lines[j].startswith("|"):
        j += 1  # j = ngay dưới dòng cuối của bảng: chỉ CHÈN, không đụng dòng cũ
    lines.insert(j, dong)
    p.write_text("\n".join(lines).rstrip("\n") + "\n\n" + chi_tiet + "\n", encoding="utf-8")


def main(a):
    run = pathlib.Path(a.run)
    run_id = run.name
    meta_path = run / "meta.json"
    exp = pathlib.Path(a.experiments)
    if meta_path.exists():
        sys.exit(f"DỪNG: {meta_path} đã có. Mỗi vòng ghi một lần; chạy lại thì đặt run_id mới.")
    if exp.exists() and f"| {run_id} |" in exp.read_text(encoding="utf-8"):
        sys.exit(f"DỪNG: {run_id} đã có dòng trong {exp}. Không sửa dòng cũ.")

    diem, split = doc_diem(run), doc_split(a.eval)
    la = [i for i in diem if tac_vu(i) not in split]
    if la:
        sys.exit(f"DỪNG: {len(la)} id không có trong {a.eval} (ví dụ {la[:3]}): scores.csv sinh từ bộ khác?")
    dev = sorted(i for i in diem if split[tac_vu(i)] == "dev")
    test = sorted(i for i in diem if split[tac_vu(i)] == "test")
    chi_so = {"dev": f"{sum(diem[i] for i in dev)}/{len(dev)}" if dev else None,
              "test": f"{sum(diem[i] for i in test)}/{len(test)}" if test else None}
    m = run / "metrics.json"  # eval_project.py ghi file này nếu bạn đã chạy nó
    if m.exists():
        chi_so["eval_project"] = json.loads(m.read_text(encoding="utf-8"))

    eval_hash = sha256(a.eval)
    prop = pathlib.Path(a.proposal)
    canh_bao = []
    if prop.exists() and eval_hash not in prop.read_text(encoding="utf-8"):
        canh_bao.append("hash bộ đánh giá KHÁC hash ở PROPOSAL.md mục 5")

    so_sanh = None
    if a.so_voi:
        cu = doc_diem(a.so_voi)
        chung = [i for i in test if i in cu]
        if len(chung) != len(test):
            canh_bao.append(f"chỉ {len(chung)}/{len(test)} câu test chung với {a.so_voi}")
        b, c, p = so_cap(cu, diem, chung)
        so_sanh = {"so_voi": pathlib.Path(a.so_voi).name, "b_dung_thanh_sai": b, "c_sai_thanh_dung": c,
                   "p_mcnemar": round(p, 4), "tap": "test",
                   "cau_hong": [i for i in chung if cu[i] == 1 and diem[i] == 0]}

    cfg_hash = sha256(a.config)
    meta = {"run_id": run_id, "ngay": datetime.datetime.now().isoformat(timespec="seconds"),
            "gia_thuyet": a.gia_thuyet, "thay_doi": a.thay_doi,
            "git": git_hash(run.resolve().parent), "config_path": a.config, "config_sha256": cfg_hash,
            "config": json.loads(pathlib.Path(a.config).read_text(encoding="utf-8")),
            "eval_path": a.eval, "eval_sha256": eval_hash, "chi_so": chi_so, "so_sanh": so_sanh,
            "quyet_dinh": a.quyet_dinh, "ghi_chu": a.ghi_chu, "canh_bao": canh_bao, "lenh": sys.argv}
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    p_txt = "—"
    if so_sanh:
        p_txt = (f"{so_sanh['p_mcnemar']:.3f}".replace(".", ",") + f" (b={so_sanh['b_dung_thanh_sai']}, "
                 f"c={so_sanh['c_sai_thanh_dung']}, so {so_sanh['so_voi']})")
    commit = f"{meta['git'] or 'không có git'} / cfg {cfg_hash[:8]}"
    ghi_chu = "; ".join([a.ghi_chu] + canh_bao) if a.ghi_chu else "; ".join(canh_bao)
    dong = "| " + " | ".join(o(x) for x in [run_id, meta["ngay"][:10], a.gia_thuyet, a.thay_doi, commit,
                                             chi_so["dev"] or "—", chi_so["test"] or "—", p_txt,
                                             a.quyet_dinh, ghi_chu or "—"]) + " |"
    chi_tiet = (f"### {run_id} — {a.thay_doi}\n\n"
                f"- Giả thuyết (chép từ dòng viết TRƯỚC khi chạy): {a.gia_thuyet}\n"
                f"- Lệnh: `{' '.join(sys.argv)}`\n"
                f"- Commit / config: {commit}; bộ đánh giá sha256 {eval_hash[:12]}…\n"
                f"- Kết quả: dev {chi_so['dev'] or '—'}, test {chi_so['test'] or '—'}; p {p_txt}\n"
                f"- Câu bị hỏng đi (đọc lại từng câu): {', '.join(so_sanh['cau_hong']) if so_sanh else '—'}\n"
                f"- Quyết định: {a.quyet_dinh}. Vì sao: ___\n"
                f"- Bài học cho vòng sau: ___")
    them_dong(exp, dong, chi_tiet)
    print(dong)
    print(f"-> {meta_path}, {exp}" + (f"\nCẢNH BÁO: {'; '.join(canh_bao)}" if canh_bao else ""))


def demo():
    """Dữ liệu GIẢ: 10 câu dev + 50 câu test, ba vòng có cùng số câu test đúng, b, c như ví dụ đề 1."""
    import random
    d = pathlib.Path("demo_log")
    if d.exists():
        sys.exit("demo_log/ đã có; xoá thư mục rồi chạy lại.")
    (d / "data").mkdir(parents=True)
    (d / "configs").mkdir()
    E = [{"id": f"e{i + 1:02d}", "split": "dev" if i < 10 else "test"} for i in range(60)]
    (d / "data/eval_set.jsonl").write_text("".join(json.dumps(e) + "\n" for e in E), encoding="utf-8")
    test = [e["id"] for e in E[10:]]
    rng = random.Random(19)
    v1 = {i: int(k < 32) for k, i in enumerate(test)}            # 32/50
    sai1 = [i for i in test if v1[i] == 0]
    dung1 = [i for i in test if v1[i] == 1]
    v2 = dict(v1)
    for i in dung1[:2]:
        v2[i] = 0                                                  # b = 2
    for i in sai1[:3]:
        v2[i] = 1                                                  # c = 3 -> 33/50
    v3 = dict(v1)
    v3[dung1[5]] = 0                                               # b = 1
    for i in sai1[:6]:
        v3[i] = 1                                                  # c = 6 -> 37/50
    for ten, v, cfg in [("v1_hybrid", v1, {"mode": "hybrid", "k": 4}),
                        ("v2_k8", v2, {"mode": "hybrid", "k": 8}),
                        ("v3_rerank", v3, {"mode": "hybrid", "k": 4, "rerank_top": 20})]:
        r = d / "runs" / ten
        r.mkdir(parents=True)
        dev = {e["id"]: int(rng.random() < 0.6) for e in E[:10]}  # dev GIẢ, ngẫu nhiên
        with open(r / "scores.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["id", "correct"])
            w.writerows([[i, c] for i, c in {**dev, **v}.items()])
        (d / "configs" / f"{ten}.json").write_text(json.dumps(cfg), encoding="utf-8")
    vong = [("v1_hybrid", None, "Mốc", "(ví dụ gốc không ghi)", "Hybrid RRF, top-4"),
            ("v2_k8", "v1_hybrid", "Bỏ", "Nếu tăng k từ 4 lên 8 thì đúng tăng 2–4 câu", "k = 4 lên 8"),
            ("v3_rerank", "v1_hybrid", "Giữ", "Nếu thêm reranker top-20 lên top-4 thì đúng tăng 4–6 câu",
             "Reranker top-20 lên top-4")]
    for ten, so_voi, qd, gt, td in vong:
        argv = [f"{d}/runs/{ten}", "--config", f"{d}/configs/{ten}.json", "--eval", f"{d}/data/eval_set.jsonl",
                "--experiments", f"{d}/EXPERIMENTS.md", "--proposal", f"{d}/PROPOSAL.md",
                "--gia-thuyet", gt, "--thay-doi", td, "--quyet-dinh", qd]
        if so_voi:
            argv += ["--so-voi", f"{d}/runs/{so_voi}"]
        main(parser().parse_args(argv))
    print("\nThử ghi lại v2_k8 lần nữa (phải bị chặn):")
    try:
        main(parser().parse_args([f"{d}/runs/v2_k8", "--config", f"{d}/configs/v2_k8.json", "--eval",
                                  f"{d}/data/eval_set.jsonl", "--experiments", f"{d}/EXPERIMENTS.md",
                                  "--gia-thuyet", "x", "--thay-doi", "x", "--quyet-dinh", "Bỏ"]))
    except SystemExit as e:
        print(e)


def parser():
    ap = argparse.ArgumentParser()
    ap.add_argument("run", help="thư mục runs/<run_id> có scores.csv")
    ap.add_argument("--config", required=True)
    ap.add_argument("--eval", required=True, help="file đánh giá có trường split")
    ap.add_argument("--gia-thuyet", required=True)
    ap.add_argument("--thay-doi", required=True)
    ap.add_argument("--quyet-dinh", required=True, choices=["Mốc", "Giữ", "Bỏ"])
    ap.add_argument("--so-voi", help="runs/<run_id> của vòng tốt nhất hiện tại")
    ap.add_argument("--ghi-chu", default="")
    ap.add_argument("--experiments", default="EXPERIMENTS.md")
    ap.add_argument("--proposal", default="PROPOSAL.md")
    return ap


if __name__ == "__main__":
    if "--demo" in sys.argv:
        demo()
    else:
        main(parser().parse_args())
```

Kết quả thật của `python log_run.py --demo` trong sandbox (Python 3.13, không có git). Dữ liệu là GIẢ: cột Test được dựng cho trùng số câu đúng, b và c của ví dụ đề 1; cột Dev là số ngẫu nhiên, không mang ý nghĩa. Ngày và hash config sẽ khác trên máy bạn.

```text
| v1_hybrid | 2026-11-04 | (ví dụ gốc không ghi) | Hybrid RRF, top-4 | không có git / cfg aee6096b | 7/10 | 32/50 | — | Mốc | — |
-> demo_log/runs/v1_hybrid/meta.json, demo_log/EXPERIMENTS.md
| v2_k8 | 2026-11-04 | Nếu tăng k từ 4 lên 8 thì đúng tăng 2–4 câu | k = 4 lên 8 | không có git / cfg 91e0d30a | 10/10 | 33/50 | 1,000 (b=2, c=3, so v1_hybrid) | Bỏ | — |
-> demo_log/runs/v2_k8/meta.json, demo_log/EXPERIMENTS.md
| v3_rerank | 2026-11-04 | Nếu thêm reranker top-20 lên top-4 thì đúng tăng 4–6 câu | Reranker top-20 lên top-4 | không có git / cfg aba9b8fe | 5/10 | 37/50 | 0,125 (b=1, c=6, so v1_hybrid) | Giữ | — |
-> demo_log/runs/v3_rerank/meta.json, demo_log/EXPERIMENTS.md

Thử ghi lại v2_k8 lần nữa (phải bị chặn):
DỪNG: demo_log/runs/v2_k8/meta.json đã có. Mỗi vòng ghi một lần; chạy lại thì đặt run_id mới.
```

Hai p in ra khớp với tính tay ở ví dụ đề 1: 1,0 và 0,125. Trong `demo_log/EXPERIMENTS.md`, mục chi tiết của `v3_rerank` có dòng `Câu bị hỏng đi (đọc lại từng câu): e16`, còn `meta.json` ghi đủ 64 ký tự hash của config và của bộ đánh giá. Hai dòng "Vì sao" và "Bài học" để `___`: script không viết hộ bạn phần này.

Khi chạy trong repo git, cột Commit hiện dạng `1a055b6+bẩn` nếu còn file chưa commit. Thấy `+bẩn` thì commit code và config trước, đặt run\_id mới, rồi chạy lại: commit có chữ `bẩn` không dựng lại được.

**Thứ tự một vòng với nhật ký:**

1. Viết giả thuyết một dòng vào mục chi tiết của `EXPERIMENTS.md`, commit file. Commit này là bằng chứng bạn viết dự đoán trước khi có kết quả.
2. Sửa đúng một thứ, thử và chỉnh trên dev.
3. Commit code và config, chạy `run_baseline.py` với run\_id mới.
4. Chạy `eval_project.py bang` nếu đề cần thêm chỉ số ngoài số câu đúng.
5. Chạy `log_run.py` với `--so-voi` là vòng tốt nhất hiện tại, điền "Vì sao" và "Bài học", commit `EXPERIMENTS.md` cùng `runs/<run_id>/`.

### Quy tắc ghi

- **Không sửa dòng cũ.** Ghi sai thì thêm dòng mới, Ghi chú ghi "sửa dòng `v2_k8`: …". Chạy lại một vòng thì đặt run\_id mới (`v2_k8_lan2`). `log_run.py` dừng khi run\_id đã có, và bạn không vá quanh nó. Lịch sử git cho người hướng dẫn thấy dòng nào bị đổi.
- **Ghi cả vòng thất bại.** Mọi lần chạy trên test đều có một dòng, kể cả vòng bị bỏ, vòng lỗi giữa chừng và các dòng ablation. Bảng chỉ có vòng thành công là bảng đã lọc, và p của nó không còn đúng: thử 10 lần thì dễ có một lần "đẹp" do may.
- **Không nhìn test giữa chừng.** Trong một vòng, mọi lần thử và chỉnh làm trên dev. Bộ test chạy một lần ở cuối vòng, sau khi thay đổi đã commit, rồi ghi ngay vào nhật ký. Chạy test xong mà chỉnh tiếp thì đó là vòng mới, có dòng mới. Theo quy tắc tuần 18, bạn được đếm nhãn lỗi trên kết quả test để chọn hướng, nhưng không được sửa prompt hay thêm dữ liệu nhắm vào một câu test cụ thể.
- **Mỗi dòng một thay đổi, so với vòng tốt nhất.** `--so-voi` là vòng đang giữ, không phải vòng ngay trước. Trong ví dụ, vòng 3 so với `v1_hybrid` vì `v2_k8` đã bị bỏ.
- **Hash phải khớp.** Hash bộ đánh giá trong mọi dòng phải trùng dòng "Bộ test" của `PROPOSAL.md`. Nâng lên eval-v1.1 thì ghi một dòng riêng nói rõ việc đó, rồi chạy lại các vòng đã giữ với run\_id mới. Dòng trên v1 và dòng trên v1.1 không so với nhau.

### Lỗi thường gặp khi ghi nhật ký

| Lỗi | Hậu quả | Cách tránh |
| --- | --- | --- |
| Viết giả thuyết sau khi thấy kết quả | Mọi vòng đều "đúng dự đoán"; người hướng dẫn không tin được | Commit dòng giả thuyết trước khi chạy (bước 1 ở trên) |
| Chỉ ghi số tổng, không giữ `scores.csv` | Không tính được b, c, p với vòng sau | Commit cả thư mục `runs/<run_id>/` |
| Ghi "trên bản mới nhất" thay vì commit | Ba tuần sau không dựng lại được 37/50 | Để `log_run.py` ghi commit; thấy `+bẩn` thì commit rồi chạy lại |
| Chạy lại cùng run\_id, ghi đè kết quả cũ | Mất lần chạy đầu; hai số khác nhau mà cùng một tên | Mỗi lần chạy một run\_id mới |
| Xoá dòng vòng bị bỏ cho bảng "gọn" | REPORT không giải thích được vì sao chọn reranker; số lần thử bị giấu | Giữ dòng, ghi `Bỏ` và bài học |
| Đổi hai thứ trong một dòng ("k = 8 + prompt mới") | Không tách được công từng thứ; bảng ablation thiếu dòng | Tách thành hai vòng, hai run\_id |
| So với vòng ngay trước thay vì vòng tốt nhất | p của vòng 3 so với `v2_k8` (vòng đã bỏ) không nói gì về hệ đang giữ | `--so-voi` là vòng có quyết định `Giữ` gần nhất, hoặc `Mốc` |
| Chạy test nhiều lần trong một vòng, chỉ ghi lần đẹp | Học thuộc bộ test; số trong REPORT cao hơn số thật | Chỉnh trên dev; test một lần mỗi vòng, lần nào cũng có dòng |
| Sửa một câu `nhan_sai` mà không ghi | Hash đổi; vòng mới và vòng cũ đo trên hai bộ khác nhau | Ghi dòng eval-v1.1, cập nhật `PROPOSAL.md`, chạy lại các vòng đã giữ |
| Chép số minh họa của tab này (32, 37, 0,125) vào nhật ký của mình | Nhật ký chứa số không do máy bạn chạy ra | Mọi số trong nhật ký do `log_run.py` đọc từ `runs/` của bạn |

## Lỗi thường gặp khi làm dự án

Phần lớn lỗi ở tuần 19 không làm script báo lỗi. Script vẫn chạy và in ra một con số trông hợp lý, nhưng con số đó sai. Các mục "Hiểu lầm" và bảng lỗi khi ghi nhật ký ở trên nói *đừng làm gì*. Bảng dưới đây bổ sung hai thứ: **dấu hiệu** cho thấy bạn đang mắc lỗi, và **công cụ** trong khóa giúp bắt được lỗi đó. Có 16 lỗi, chia thành 5 nhóm. Mọi số trong các ví dụ tính tay là số minh họa, không phải số đo.

### Quy trình

| Lỗi | Dấu hiệu nhận biết | Vì sao hại (tính tay) | Cách tránh | Phát hiện bằng |
| --- | --- | --- | --- | --- |
| Đổi nhiều thứ một lúc | `git diff` giữa hai file config khác nhau hơn một dòng; cột "Thay đổi duy nhất" phải viết bằng chữ "và" | Ví dụ: bật k = 8 cùng reranker, được +5 câu. Riêng k = 8 có thể đã làm hỏng 2 câu cũ như `v2_k8`, tức reranker thật ra đóng góp nhiều hơn 5 câu, nhưng bạn không biết là bao nhiêu | Mỗi thay đổi một config, một run\_id, một dòng | `git diff configs/`; cột "Thay đổi duy nhất" của `log_run.py` |
| Nhìn test khi chỉnh | Bạn nhớ được id của câu test hay sai; mở `preds.jsonl` của tập test trong lúc sửa prompt | Mỗi lần sửa nhắm vào một câu test là cộng 2 điểm % cho riêng bộ test này. Sang dữ liệu mới, phần điểm đó mất | Chỉnh trên dev. Test chạy một lần ở cuối vòng | Số lần chạy test phải bằng số dòng trong `EXPERIMENTS.md`; so bằng `scores_test.csv` của `eval_project.py` |
| Không ghi vòng thất bại | Bảng tổng hợp chỉ có các dòng `Giữ`; `runs/` có nhiều thư mục hơn số dòng trong bảng | Giả sử mỗi lần thử có 5% khả năng đạt p < 0,05 chỉ do may. Thử 10 lần thì khả năng có ít nhất một lần "đẹp" là 1 − 0,95¹⁰ ≈ 1 − 0,60 = 0,40 | Mọi lần chạy test đều có dòng, kể cả dòng `Bỏ` | Đếm thư mục trong `runs/` rồi so với số dòng trong `EXPERIMENTS.md` |
| Chạy một lần đã kết luận | Báo "tăng 2 câu" mà không có b, c, p | b = 0, c = 2: p = 2 × C(2,0) / 2² = 2 × 1/4 = 0,5. Với 50 câu, chênh 2 câu không nói lên gì | Luôn báo cặp (b, c), p và KTC; đề 3 chạy mỗi tác vụ 3 lần | `compare_runs.py`, `eval_project.py so` |

### Dữ liệu

| Lỗi | Dấu hiệu nhận biết | Vì sao hại (tính tay) | Cách tránh | Phát hiện bằng |
| --- | --- | --- | --- | --- |
| Rò rỉ test vào train hoặc few-shot | Điểm của vòng LoRA hay few-shot cao bất thường ở đúng những câu có cách hỏi giống dữ liệu train; kiểm trùng nguyên văn ra 0 nhưng câu train chỉ khác câu test vài chữ | Model trả đúng vì đã thấy gần như cùng câu đó, nên điểm đo khả năng thuộc bài chứ không đo khả năng làm | Viết dữ liệu train từ văn bản hoặc mẫu câu khác với test (`MAU_TEST` của đề 2); few-shot lấy từ train | `check_week18.py --train`, dòng "cau test trung voi train" của `make_data_cls.py`; tự đọc 10 cặp gần giống |
| Test quá nhỏ | KTC của tỉ lệ đúng rộng hơn mức tăng bạn mong đợi | 35/50: SE = √(0,7 × 0,3 / 50) ≈ 0,065, KTC ± 12,7 điểm %. Muốn hẹp còn một nửa phải có gấp 4 lần số câu: 200 câu cho ± 6,4 điểm % | Chốt cỡ bộ test ở tuần 18, trước khi đóng băng; tăng câu sau ngày đóng băng thì phải lên phiên bản mới | `eval_project.py bang` (cột KTC 95%) |
| Nhãn sai trong bộ test | Lúc đọc output sai, bạn thấy model đúng còn đáp án chuẩn thì sai; nhãn `nhan_sai` xuất hiện trong bảng lỗi | 3 câu có nhãn sai thì trần là 47/50. Một vòng sửa đúng 3 câu đó lại bị chấm là hỏng 3 câu, nên ngưỡng "hỏng không quá 1 câu" bỏ nhầm một cải tiến thật | Gán `nhan_sai` trong bảng lỗi; sửa thì nâng lên eval-v1.1 và chạy lại các vòng đã giữ | `error_table.py`; hash bộ test do `eval_project.py` in ra so với dòng "Bộ test" của `PROPOSAL.md` |

### Đánh giá

| Lỗi | Dấu hiệu nhận biết | Vì sao hại (tính tay) | Cách tránh | Phát hiện bằng |
| --- | --- | --- | --- | --- |
| Judge cùng model với thí sinh | `judge.py` gọi đúng model và server mà hệ đang thi dùng | Judge có thể chấm cao những câu trả lời giống cách nó tự viết. Lỗi của thí sinh và lỗi của judge cùng hướng nên không bù trừ nhau | Dùng `auto_grade.py` làm số chính. Judge chỉ là số phụ, cho tới khi độ khớp với chấm tay đạt ngưỡng | `agreement.py` (kappa kèm KTC trên 20 câu chấm tay) |
| Position bias khi so cặp | `judge.py pair` chỉ chạy một thứ tự; kết quả lật khi đổi chỗ A và B | Ví dụ: 50 cặp, chỉ 30 cặp cho cùng kết quả ở cả hai thứ tự. Tỉ lệ nhất quán là 30/50 = 60%, tức 20 cặp được quyết định bởi vị trí chứ không phải bởi nội dung | Luôn chạy cả hai thứ tự, báo tỉ lệ nhất quán; cặp không nhất quán tính là hòa | `judge.py pair` hai thứ tự, như Bước 7 Lab 15 |
| So sánh không ghép cặp | So hai con số tổng, hoặc xem hai KTC có chồng nhau không | 30/50 có KTC \[0,46; 0,74\], 36/50 có KTC \[0,60; 0,84\]. Hai khoảng chồng nhau. Nhưng nếu b = 0, c = 6 thì p McNemar = 2 × 1/2⁶ ≈ 0,031 | So từng câu trên cùng bộ câu hỏi; chỉ dùng `scores_test.csv` | `compare_runs.py` (in "CẢNH BÁO: hai lần chạy không cùng bộ câu hỏi!" khi lệch) |

### Kỹ thuật

| Lỗi | Dấu hiệu nhận biết | Vì sao hại (tính tay) | Cách tránh | Phát hiện bằng |
| --- | --- | --- | --- | --- |
| Seed không cố định | Chạy lại `make_data_cls.py` hay `tao_kho_de3.py` ra file khác; KTC bootstrap đổi giữa hai lần in | Dữ liệu đổi thì hash đổi, và vòng mới đo trên một bộ khác vòng cũ | Giữ seed trong code (13, 18, `seed=0`); ghi seed vào mục 5 `PROPOSAL.md` | `sha256sum` file dữ liệu so với hash đã ghi |
| Temperature khác 0 khi so sánh | `runs/v0_lan2/scores.csv` khác `runs/v0/scores.csv` dù cùng config | Nếu hai lần chạy cùng config đã lệch nhau 3–4 câu, thì một vòng "+4 câu" có thể chỉ là dao động đó | temperature = 0 ở mọi lần chạy đánh giá; cùng thiết lập `cache_prompt` cho hai vòng | `check_week18.py` (mục chạy lại `v0_lan2`); `compare_runs.py` trên hai lần chạy cùng config phải ra b = 0, c = 0 |
| Cache cũ | Đã đổi model hay prompt mà `scores.csv` mới giống hệt vòng trước; chạy nhanh bất thường | Vòng cải tiến trông như "không tác dụng" (b = 0, c = 0), và bạn bỏ một thay đổi có thể có ích | Khoá cache gồm tên model, phiên bản prompt, temperature, văn bản vào; không cache câu trả lời của model đang cải tiến | `compare_runs.py` ra b = 0, c = 0 sau một thay đổi thật thì nghi cache; xoá `cache/` rồi chạy lại để đối chứng |
| Phiên bản thư viện, model đổi ngầm | Máy khác hay sau `pip install -U` cho số khác; `recall@4_bm25` khác số đã ghi | Bạn so vòng mới (thư viện mới) với vòng cũ (thư viện cũ), tức hai thứ thay đổi một lúc | `pip freeze > runs/<run_id>/pip_freeze.txt`; ghi ID mà `ollama list` in ra hoặc hash file GGUF vào ghi chú. Chạy mọi vòng trên cùng một máy: Mac M3 16 GB (MLX/Metal) và RTX 5060 8 GB (CUDA) có thể lệch vài câu dù cùng config; đổi máy thì chạy lại baseline trên máy mới với run\_id mới | `log_run.py` ghi commit và hash config nhưng không ghi thư viện, nên `diff` hai file `pip_freeze.txt` |

### Quản lý thời gian

| Lỗi | Dấu hiệu nhận biết | Vì sao hại (tính tay) | Cách tránh | Phát hiện bằng |
| --- | --- | --- | --- | --- |
| Tối ưu sớm | Đo tốc độ, lượng tử hoá KV trước khi có vòng chất lượng nào được `Giữ` | Mỗi buổi là 3 giờ trong 36 giờ cả dự án. Một buổi tối ưu cho hệ sau đó bị thay là mất khoảng 8% quỹ giờ | Tối ưu ở buổi 3, trên bản đã chốt, bắt đầu từ `timing.csv` | Bảng tổng hợp chưa có dòng `Giữ` mà đã có dòng tối ưu |
| Đề quá to | Hết buổi 1 tuần 18 chưa xong dữ liệu; kế hoạch cần nhiều thành phần chưa từng chạy ở lab | Một lần đánh giá 50 câu ước lượng cỡ 6 phút, nhưng viết dữ liệu ước lượng 4–5 giờ, tức gần 2 buổi. Thêm một thành phần nữa là hết chỗ cho vòng 3 | Cắt phạm vi trong mục 1 ("Ngoài phạm vi"); dùng phương án dự phòng ở mục 7 | Đối chiếu mục 8 `PROPOSAL.md` với ngày thật; mục "Viết dữ liệu quá giờ" ở bảng rủi ro |
| Bỏ qua baseline | Dòng đầu tiên trong `EXPERIMENTS.md` không phải `Mốc`; không có `runs/v0/` | "RAG 35/50" không nói được gì khi không biết model gốc đạt bao nhiêu; ngưỡng thành công trong `PROPOSAL.md` không có gì để so | Chạy `v0` và `v0_lan2` trước mọi vòng cải tiến | `check_week18.py` (mục `runs/v0/scores.csv`); `log_run.py --quyet-dinh Mốc` |

### Ba câu chuyện (ví dụ giả định)

**"+5 câu" chỉ còn +2.** An chạy `v3_rerank` được 37/50, so với 32/50 của `v1_hybrid`. Trước khi viết vào báo cáo, An chạy lại `v1_hybrid` với run\_id `v1_hybrid_lan2` và được 34/50. `compare_runs.py` trên hai lần chạy cùng config ra b = 3, c = 5, không phải 0 và 0. An tìm ra file config vẫn còn temperature 0,7 từ một lab cũ. Sau khi đặt lại về 0 và chạy lại cả hai vòng, khoảng cách còn +2 câu. An ghi một dòng `sửa dòng v3_rerank` cùng con số mới, thay vì sửa dòng cũ.

**Cache giấu mất một cải tiến.** Bình đổi prompt (vòng `v2_prompt`), chạy xong trong vài giây, và `compare_runs.py` báo b = 0, c = 0. Bình định ghi `Bỏ`. Thấy chạy nhanh bất thường, Bình mở hàm cache và thấy khoá chỉ có câu hỏi, không có phiên bản prompt. Xoá `cache/`, sửa khoá, chạy với run\_id mới thì vòng này có b = 1, c = 4. Dòng `v2_prompt` cũ giữ nguyên; dòng mới có Ghi chú "sửa dòng v2\_prompt: cache sai khoá".

**Judge thích đáp án đứng trước.** Chi so hai vòng bằng `judge.py pair`, đặt bản mới ở vị trí A. Bản mới thắng 31/50 cặp. Đảo thứ tự, bản cũ đứng ở A lại thắng 27/50 cặp. Tỉ lệ nhất quán thấp nên kết quả "bản mới hơn" chủ yếu đến từ vị trí. Chi tính các cặp không nhất quán là hòa, báo tỉ lệ nhất quán trong `EXPERIMENTS.md`, và dùng `auto_grade.py` làm số chính như `PROPOSAL.md` đã ghi.

## Checklist review giữa kỳ

Trước buổi 4 tuần 19, chạy `python check_week19.py` ở `ai-roadmap/project/`. Gửi người hướng dẫn `EXPERIMENTS.md`, thư mục `runs/` và output của script. Buổi review đi qua 10 câu hỏi bên dưới và kết thúc bằng đúng một trong ba quyết định: tiếp tục, thu hẹp, hoặc quay về baseline mạnh hơn.

**Vì sao cần.** Sau buổi 4, tuần 20 chỉ còn 4 buổi (12 giờ) cho README, báo cáo, demo và cổng 5. Cổng 5 đòi sản phẩm "chạy được trên máy ở công ty, có đánh giá định lượng", và tiêu chí đo lường có kỷ luật chiếm 25% điểm. `REPORT` chép số từ nhật ký. Nếu nhật ký lệch với `runs/` thì phải phát hiện bây giờ, khi còn một buổi để sửa.

**Trực giác.** Giống kiểm toán sổ sách trước khi nộp báo cáo năm: không làm lại việc kinh doanh, chỉ cộng lại từng dòng xem có khớp với hoá đơn không.

### Các mục phải đạt

Quy ước dùng trong mục này: bản cuối là dòng `Giữ` cuối cùng trong bảng tổng hợp (chưa có dòng `Giữ` thì là dòng `Mốc`). Dòng ablation có run\_id bắt đầu bằng `abl_`, chạy bằng `log_run.py` với `--so-voi` là bản cuối. Bảng lỗi của một lần chạy nằm ở `runs/<run_id>/errors.csv`, đúng định dạng `id,error_type` mà `error_table.py` đọc.

Script kiểm 14 mục đầu:

- [ ] `EXPERIMENTS.md` có tiêu đề `## Bảng tổng hợp`, và mọi dòng của bảng đủ 10 cột.
- [ ] Có ít nhất 3 dòng không phải ablation (dòng `Mốc` cộng ít nhất 2 vòng), không run\_id nào trùng.
- [ ] Mỗi dòng có `runs/<run_id>/meta.json` và `runs/<run_id>/scores.csv`.
- [ ] SHA-256 của file bộ test vẫn nằm trong `PROPOSAL.md` (dòng "Bộ test" mục 5).
- [ ] Trường `eval_sha256` của mọi `meta.json` bằng đúng hash đó.
- [ ] Cột Dev và Test của từng dòng bằng số tính lại từ `scores.csv`, tách theo trường `split` của bộ test.
- [ ] Cột p, b, c của từng dòng bằng McNemar tính lại trên tập test, so với vòng ghi trong `meta.json`.
- [ ] Mỗi vòng so với một dòng `Mốc` hoặc `Giữ` đứng phía trên nó, không so với dòng `Bỏ`.
- [ ] Cột Quyết định chỉ là `Mốc`, `Giữ`, `Bỏ`; mọi dòng trừ `Mốc` có giả thuyết, không còn `___`.
- [ ] Có ít nhất 1 dòng `abl_` so với bản cuối.
- [ ] Các dòng `Mốc` và `Giữ` có commit trong `meta.json`, không có `+bẩn`.
- [ ] Có bảng lỗi trước, `runs/<dòng Mốc>/errors.csv`: câu có nhãn đúng bằng các câu sai trong `scores.csv`.
- [ ] Có bảng lỗi sau, `runs/<bản cuối>/errors.csv`, cùng điều kiện như trên.
- [ ] Có `runs/<bản cuối>/timing.csv` do `profile_project.py` ghi, có cột `tong`, ít nhất một dòng.

Ba mục kiểm bằng lệnh, script không làm thay:

- [ ] `python check_week18.py` với đúng tham số của tuần 18 vẫn đạt mọi mục: bộ test, baseline và lần chạy lại chưa bị đụng tới.
- [ ] `grep -n "time.sleep" profile_project.py` không in dòng nào, tức `timing.csv` đo bằng hàm thật chứ không phải LLM giả.
- [ ] Với mỗi vòng, `git log -S "<vài chữ của giả thuyết>" --oneline -- EXPERIMENTS.md` cho một commit cũ hơn commit đầu tiên của `runs/<run_id>/scores.csv` (xem bằng `git log --oneline -- runs/<run_id>/scores.csv`). Đó là bằng chứng giả thuyết được viết trước khi có kết quả.

Đề 2 ghi macro-F1 trong cột Dev và Test, nên mục "Cột Dev, Test" sẽ báo lệch. Với đề 2, so hai cột đó bằng tay với `chi_so.eval_project` trong `meta.json`. Đề 3 ghi số lần hoàn thành trên tổng (ví dụ 47/60), và mục này đếm đúng như vậy vì `scores.csv` có một dòng cho mỗi lần chạy, và id như t01\_lan1 được tra split theo t01 (hàm tac\_vu của log\_run.py).

### Script `check_week19.py`

Script dài 177 dòng và chỉ dùng thư viện chuẩn. Nó phải nằm cạnh `check_week18.py` và `log_run.py`, vì dùng lại `ghi`, `doc_jsonl`, `doc_diem` của tuần 18, cùng `COT`, `DAU_BANG`, `sha256`, `mcnemar_exact` của `log_run.py`. Hàm tac\_vu (bỏ hậu tố \_lan của đề 3) cũng lấy từ log\_run.py. Nhờ vậy, tiêu đề bảng, công thức p và cách tách dev/test là một với lúc ghi nhật ký. Mã thoát là 0 khi mọi mục đạt, 1 khi có mục hỏng. Thiếu `meta.json`, script vẫn đọc tên vòng được so từ chữ `so <run_id>` trong ô p, để mục p vẫn được kiểm.

```python
# check_week19.py — kiểm checklist review giữa kỳ tuần 19, chỉ dùng thư viện chuẩn của Python
# Đặt cạnh check_week18.py và log_run.py (ai-roadmap/project/): script dùng lại hàm của hai file đó.
# Cách dùng (đứng ở ai-roadmap/project/):
#   python check_week19.py --eval data/eval_set.jsonl
# Quy ước: dòng ablation có run_id bắt đầu bằng abl_ ; bảng lỗi là runs/<run_id>/errors.csv (id,error_type)
import argparse
import csv
import json
import re
from pathlib import Path

import check_week18 as c18                                   # ghi(), ket_qua, doc_jsonl(), doc_diem()
from log_run import COT, DAU_BANG, mcnemar_exact, sha256, tac_vu  # cùng bảng, cùng p, cùng cách tách _lan

ghi = c18.ghi


def doc_bang(exp_text):
    """Các dòng của bảng tổng hợp -> list dict theo COT. Bỏ dòng tiêu đề và dòng ---."""
    lines = exp_text.splitlines()
    if DAU_BANG not in lines:
        return None
    rows, j = [], lines.index(DAU_BANG) + 1
    while j < len(lines) and not lines[j].startswith("|"):
        j += 1
    while j < len(lines) and lines[j].startswith("|"):
        o = [x.strip() for x in lines[j].strip().strip("|").split("|")]
        if o[0] != COT[0] and not set(o[0]) <= set("-: "):
            rows.append(dict(zip(COT, o + [""] * (len(COT) - len(o)))) | {"_so_o": len(o)})
        j += 1
    return rows


def ten(run_id):
    return run_id.strip("` ")


def dem(diem, ids):
    return f"{sum(diem[i] == '1' for i in ids)}/{len(ids)}" if ids else "—"


def doc_loi(path):
    with open(path, newline="", encoding="utf-8") as f:
        return {r["id"]: r["error_type"].strip() for r in csv.DictReader(f)}


def main(a):
    goc = Path(a.root)
    exp = goc / a.experiments
    if not exp.exists():
        ghi(f"{a.experiments} tồn tại", False)
        return
    bang = doc_bang(exp.read_text(encoding="utf-8"))
    if bang is None:
        ghi(f"{a.experiments} có tiêu đề '{DAU_BANG}'", False)
        return
    lech_cot = [r["run_id"] for r in bang if r["_so_o"] != len(COT)]
    ghi(f"Bảng tổng hợp đủ {len(COT)} cột ở mọi dòng", not lech_cot, f"sai số cột: {lech_cot}" if lech_cot else "")

    # 1. Số vòng, run_id không trùng, mỗi dòng có meta.json + scores.csv
    ids = [ten(r["run_id"]) for r in bang]
    vong = [i for i in ids if not i.startswith(a.abl)]
    trung = sorted({i for i in ids if ids.count(i) > 1})
    ghi(f"≥ {a.min_vong} vòng trong EXPERIMENTS.md (không tính abl_), run_id không trùng",
        len(vong) >= a.min_vong and not trung, f"{len(vong)} vòng: {vong}" + (f"; trùng {trung}" if trung else ""))
    runs = goc / a.runs
    thieu = [i for i in ids if not (runs / i / "meta.json").exists() or not (runs / i / "scores.csv").exists()]
    ghi("Mỗi dòng có runs/<run_id>/meta.json và scores.csv", not thieu, f"thiếu: {thieu}" if thieu else "")
    meta = {i: json.loads((runs / i / "meta.json").read_text(encoding="utf-8"))
            for i in ids if (runs / i / "meta.json").exists()}

    # 2. Hash bộ test: trùng PROPOSAL.md và trùng mọi meta.json
    ev = goc / a.eval
    if not ev.exists():
        ghi(f"Bộ test {a.eval} tồn tại", False)
        return
    h = sha256(ev)
    prop = goc / a.proposal
    ghi("Hash SHA-256 của bộ test vẫn là hash ghi trong PROPOSAL.md",
        prop.exists() and h in prop.read_text(encoding="utf-8"), f"sha256 hiện tại {h[:12]}…")
    khac = [i for i, m in meta.items() if m.get("eval_sha256") != h]
    ghi("Mọi meta.json chạy trên cùng bộ test đó", not khac, f"khác hash: {khac}" if khac else "")

    # 3. Số trong bảng = số tính lại từ scores.csv
    split = {e["id"]: e.get("split", "test") for e in c18.doc_jsonl(ev)}
    diem = {i: dict(c18.doc_diem(runs / i / "scores.csv")) for i in ids if (runs / i / "scores.csv").exists()}
    sai_so = []
    for r in bang:
        i = ten(r["run_id"])
        if i not in diem:
            continue
        d = diem[i]
        for cot, sp in (("Dev", "dev"), ("Test", "test")):
            dung = dem(d, sorted(k for k in d if split.get(tac_vu(k)) == sp))
            if r[cot].strip("` ") != dung:
                sai_so.append(f"{i} {cot}: bảng {r[cot]}, tính lại {dung}")
    ghi("Cột Dev, Test khớp số tính lại từ runs/<run_id>/scores.csv", not sai_so, "; ".join(sai_so))

    sai_p, sai_ss = [], []
    for k, r in enumerate(bang):
        i = ten(r["run_id"])
        ss = (meta.get(i) or {}).get("so_sanh")      # thiếu meta.json thì đọc "so <run_id>" trong ô p
        m_so = re.search(r"so\s+`?([\w.-]+)", r["p so với vòng tốt nhất"])
        cu = ss["so_voi"] if ss else (m_so.group(1) if m_so else None)
        if not cu:
            if r["Quyết định"] != "Mốc":
                sai_ss.append(f"{i}: không ghi so với vòng nào")
            continue
        truoc = {ten(x["run_id"]): x["Quyết định"] for x in bang[:k]}
        if truoc.get(cu) not in ("Mốc", "Giữ"):
            sai_ss.append(f"{i} so với {cu} ({truoc.get(cu, 'không có dòng phía trên')})")
        if cu not in diem or i not in diem:
            continue
        test = [q for q in diem[i] if split.get(tac_vu(q)) == "test" and q in diem[cu]]
        b = sum(diem[cu][q] == "1" and diem[i][q] == "0" for q in test)
        c = sum(diem[cu][q] == "0" and diem[i][q] == "1" for q in test)
        p = mcnemar_exact(b, c)
        o = r["p so với vòng tốt nhất"]
        m = re.match(r"\s*([\d.,]+)", o)
        mb, mc = re.search(r"b\s*=\s*(\d+)", o), re.search(r"c\s*=\s*(\d+)", o)
        if not (m and mb and mc) or int(mb.group(1)) != b or int(mc.group(1)) != c \
                or abs(float(m.group(1).replace(",", ".")) - p) > 0.006:
            sai_p.append(f"{i}: bảng '{o}', tính lại p={p:.3f} b={b} c={c}")
    ghi("Cột p, b, c khớp McNemar tính lại trên tập test", not sai_p, "; ".join(sai_p))
    ghi("Mỗi vòng so với một dòng Mốc/Giữ đứng trên nó", not sai_ss, "; ".join(sai_ss))

    qd = [ten(r["run_id"]) for r in bang if r["Quyết định"] not in ("Mốc", "Giữ", "Bỏ")]
    gt = [ten(r["run_id"]) for r in bang if r["Quyết định"] != "Mốc"
          and (not r["Giả thuyết"].strip() or "___" in r["Giả thuyết"])]
    ghi("Quyết định là Mốc/Giữ/Bỏ; mọi vòng (trừ Mốc) có giả thuyết", not qd and not gt,
        (f"quyết định lạ: {qd} " if qd else "") + (f"thiếu giả thuyết: {gt}" if gt else ""))

    # 4. Bản cuối, ablation, commit sạch
    giu = [ten(r["run_id"]) for r in bang if r["Quyết định"] == "Giữ" and not ten(r["run_id"]).startswith(a.abl)]
    moc = [ten(r["run_id"]) for r in bang if r["Quyết định"] == "Mốc"]
    cuoi = (giu or moc or [None])[-1]
    abl = [i for i in ids if i.startswith(a.abl) and ((meta.get(i) or {}).get("so_sanh") or {}).get("so_voi") == cuoi]
    ghi(f"Có ≥ 1 dòng ablation ({a.abl}…) so với bản cuối {cuoi}", bool(abl), f"{abl}" if abl else "")
    ban = [f"{i}: {meta[i].get('git')}" for i in moc + giu if i in meta
           and (not meta[i].get("git") or "+bẩn" in meta[i]["git"])]
    ghi("Dòng Mốc/Giữ có commit sạch (có git, không +bẩn)", not ban, "; ".join(ban))

    # 5. Bảng lỗi trước (Mốc) và sau (bản cuối), nhãn khớp câu sai
    for nhan, r_id in (("trước", (moc or [None])[0]), ("sau", cuoi)):
        f = runs / str(r_id) / "errors.csv"
        if not r_id or not f.exists() or r_id not in diem:
            ghi(f"Bảng lỗi {nhan}: runs/{r_id}/errors.csv", False, "chưa có file")
            continue
        loi = doc_loi(f)
        lech = sorted(q for q in loi if bool(loi[q]) != (diem[r_id].get(q) == "0"))
        so = sum(bool(v) for v in loi.values())
        ghi(f"Bảng lỗi {nhan}: runs/{r_id}/errors.csv, nhãn đúng các câu sai", not lech,
            f"{so} câu có nhãn" + (f"; lệch {len(lech)}: {lech[:5]}" if lech else ""))

    # 6. timing.csv của bản cuối
    t = runs / str(cuoi) / "timing.csv"
    if not t.exists():
        ghi(f"Có profile runs/{cuoi}/timing.csv", False, "chưa có file")
    else:
        with open(t, newline="", encoding="utf-8") as f:
            tr = list(csv.DictReader(f))
        ok = bool(tr) and "tong" in tr[0]
        ghi(f"Có profile runs/{cuoi}/timing.csv (cột tong, ≥ 1 dòng)", ok, f"{len(tr)} dòng")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--eval", default="data/eval_set.jsonl")
    ap.add_argument("--experiments", default="EXPERIMENTS.md")
    ap.add_argument("--proposal", default="PROPOSAL.md")
    ap.add_argument("--runs", default="runs")
    ap.add_argument("--abl", default="abl_", help="tiền tố run_id của dòng ablation")
    ap.add_argument("--min-vong", type=int, default=3, help="số dòng tối thiểu, tính cả Mốc")
    main(ap.parse_args())
    print(f"\nĐạt {sum(c18.ket_qua)}/{len(c18.ket_qua)} mục")
    raise SystemExit(0 if all(c18.ket_qua) else 1)
```

### Chạy thử trên thư mục giả

Thư mục giả được dựng như một repo dự án thật (Linux, Python 3.13, có git). Dữ liệu là dữ liệu GIẢ của `python log_run.py --demo`: 10 câu dev, 50 câu test, ba vòng `v1_hybrid` 32/50, `v2_k8` 33/50, `v3_rerank` 37/50. Thêm một dòng `abl_bo_rerank` có điểm test chép từ `v1_hybrid`. Cả bốn dòng được ghi bằng `log_run.py`, và trước mỗi lần ghi đều có commit. `runs/v1_hybrid/errors.csv` gán nhãn cho 18 câu sai, theo đúng phân bố của ví dụ đề 1. `timing.csv` của `v3_rerank` do `profile_project.py --n 10` ghi, vẫn chạy với LLM giả.

Có bốn lỗi được cài vào: xoá `runs/v2_k8/meta.json`; sửa tay ô Test của `v3_rerank` từ 37/50 thành 38/50; thêm một trường vào một dòng của `data/eval_set.jsonl` sau khi đóng băng; và chưa gán nhãn lỗi cho bản cuối. Output thật:

```text
[x] Bảng tổng hợp đủ 10 cột ở mọi dòng
[x] ≥ 3 vòng trong EXPERIMENTS.md (không tính abl_), run_id không trùng  -> 3 vòng: ['v1_hybrid', 'v2_k8', 'v3_rerank']
[ ] Mỗi dòng có runs/<run_id>/meta.json và scores.csv  -> thiếu: ['v2_k8']
[ ] Hash SHA-256 của bộ test vẫn là hash ghi trong PROPOSAL.md  -> sha256 hiện tại 715a09758d7e…
[ ] Mọi meta.json chạy trên cùng bộ test đó  -> khác hash: ['v1_hybrid', 'v3_rerank', 'abl_bo_rerank']
[ ] Cột Dev, Test khớp số tính lại từ runs/<run_id>/scores.csv  -> v3_rerank Test: bảng 38/50, tính lại 37/50
[x] Cột p, b, c khớp McNemar tính lại trên tập test
[x] Mỗi vòng so với một dòng Mốc/Giữ đứng trên nó
[x] Quyết định là Mốc/Giữ/Bỏ; mọi vòng (trừ Mốc) có giả thuyết
[x] Có ≥ 1 dòng ablation (abl_…) so với bản cuối v3_rerank  -> ['abl_bo_rerank']
[x] Dòng Mốc/Giữ có commit sạch (có git, không +bẩn)
[x] Bảng lỗi trước: runs/v1_hybrid/errors.csv, nhãn đúng các câu sai  -> 18 câu có nhãn
[ ] Bảng lỗi sau: runs/v3_rerank/errors.csv  -> chưa có file
[x] Có profile runs/v3_rerank/timing.csv (cột tong, ≥ 1 dòng)  -> 10 dòng

Đạt 9/14 mục
```

Lỗi sửa bộ test làm hỏng hai mục cùng lúc: hash không còn trong `PROPOSAL.md`, và cả ba `meta.json` còn lại khác hash. Sửa ba lỗi đầu chỉ cần `git checkout runs/v2_k8/meta.json EXPERIMENTS.md data/eval_set.jsonl`, vì bản đúng đã được commit. Đây là lý do commit sau mỗi vòng. Sau đó gán nhãn 13 câu sai của `v3_rerank`. Script báo `Đạt 14/14 mục` và trả mã thoát 0. `python error_table.py` trên hai file in ra bảng trước 18 câu sai, dòng đầu `truy_xuat_truot 8 44%`, và bảng sau 13 câu sai, dòng đầu `chunk_cat_ngang 4 31%`.

Thử thêm hai lỗi nữa trên bản đã sửa. Sửa tay ô p của `v2_k8` thành `b=1` thì script báo `v2_k8: bảng '1,000 (b=1, c=3, so v1_hybrid)', tính lại p=1.000 b=2 c=3`. Gán nhãn `truy_xuat_truot` cho câu đúng `e11` thì mục bảng lỗi sau báo `lệch 1: ['e11']`. Mục `timing.csv` vẫn đạt dù file đo bằng LLM giả. Vì vậy mới có lệnh `grep "time.sleep"` trong danh sách kiểm bằng lệnh.

### 10 câu hỏi review giữa kỳ

Người hướng dẫn đọc `EXPERIMENTS.md`, `runs/` và output của script, rồi hỏi 10 câu dưới đây. Cột cuối nói một câu rơi vào "dấu hiệu cần sửa" thì dẫn tới quyết định nào ở bảng sau.

| # | Câu hỏi | Dấu hiệu tốt | Dấu hiệu cần sửa | Nếu cần sửa |
| --- | --- | --- | --- | --- |
| 1 | Cải tiến của bản cuối so với dòng `Mốc` có vượt khoảng tin cậy không? | Báo b, c, p McNemar và KTC paired bootstrap của `compare_runs.py`. Khi p > 0,05 thì ghi "chưa đủ chắc", như vòng 3 của ví dụ đề 1 (p = 0,125) | Chỉ báo hai con số tổng. Gọi +2 hay +3 câu trên 50 câu là cải tiến mà không có p | Tiếp tục, sửa cách báo trong nhật ký |
| 2 | Có đang overfit dev không? | Dev và test đi cùng hướng qua các vòng. Mọi lần chỉnh làm trên dev, test chạy một lần cuối vòng, và số thư mục trong `runs/` bằng số dòng trong bảng | Dev tăng đều mà test đứng yên hoặc giảm. Dev đề 1 chỉ có 10 câu, mỗi câu là 10 điểm %, nên dev 10/10 không chứng minh gì | Thu hẹp: bỏ các thay đổi chỉ thắng trên dev |
| 3 | Có thay đổi nào nhắm vào một câu test cụ thể không? | `git diff` giữa các config chỉ chạm tham số và prompt chung. Few-shot và dữ liệu LoRA lấy từ train, `check_week18.py` vẫn báo 0 câu trùng | Prompt hay dữ liệu train chứa chữ của một câu test. Bạn nhớ id của câu test hay sai | Quay về baseline mạnh hơn: điểm test của các vòng đó không còn dùng được |
| 4 | Mỗi vòng có đúng một thay đổi, và giả thuyết có viết trước không? | `git diff configs/` giữa hai vòng khác đúng một dòng. Lệnh `git log -S` ở danh sách trên cho thấy commit giả thuyết có trước commit kết quả | Cột "Thay đổi duy nhất" phải viết bằng chữ "và". Giả thuyết được commit cùng lúc hoặc sau `scores.csv` | Thu hẹp: chỉ giữ thay đổi tách được công bằng một dòng ablation |
| 5 | Bảng lỗi sau có đổi theo đúng giả thuyết không? | Nhãn mà vòng nhắm tới giảm (ví dụ đề 1: `truy_xuat_truot` 8 xuống 3), hoặc giải thích được lỗi đã dời sang bước khác, như vòng `v2_k8` | Tổng số câu sai giảm nhưng không nói được nhãn nào giảm. Có nhãn mới xuất hiện mà chưa ai đọc từng câu | Tiếp tục, gán nhãn lại trước buổi 4 |
| 6 | Mỗi thành phần của bản cuối có đóng góp đo được không? | Mỗi thành phần chính có một dòng `abl_`. Bỏ nó ra thì điểm giảm, kèm b, c, p | Có thành phần mà bỏ ra không đổi điểm (b = c, hoặc p gần 1) nhưng vẫn nằm trong bản cuối | Thu hẹp: bỏ thành phần đó khỏi bản cuối |
| 7 | Bản cuối có hơn baseline mạnh nhất đã đo, hay chỉ hơn baseline yếu? | So với baseline mạnh nhất của tuần 18 (đề 1: `v0` BM25 top-4; đề 2: `v0` few-shot và nhánh API làm mốc trên) theo đúng ngưỡng ở mục 5 `PROPOSAL.md` | Chỉ so với `v0_closed` hay `v0_zero`. So với baseline mạnh thì p > 0,05 hoặc thua | Quay về baseline mạnh hơn |
| 8 | Tốc độ và bộ nhớ của bản cuối có nằm trong ngưỡng không? | `timing.csv` đo bằng hàm thật. p95 và VRAM hoặc RAM đỉnh nằm trong ngưỡng ở mục 5 và mục 6 `PROPOSAL.md` | Chỉ có `timing.csv` của LLM giả. p95 vượt ngưỡng, hoặc bản cuối không vừa máy ở công ty | Thu hẹp: bỏ thành phần đắt nhất mà ablation cho thấy đóng góp ít |
| 9 | Chạy lại bản cuối từ commit trong `meta.json` có ra cùng `scores.csv` không? | `git checkout <commit>`, chạy lại trường `lenh` của `meta.json` với run\_id mới, và `compare_runs.py` ra b = 0, c = 0 | Commit có `+bẩn`, thiếu file config, hoặc lệch vài câu mà không giải thích được (temperature, cache) | Tiếp tục nếu sửa được trong buổi 4; không thì thu hẹp về dòng `Giữ` trước đó, dòng đã chạy lại được |
| 10 | Còn đủ thời gian cho tuần 20 không? | Không còn vòng nào chưa chạy. Mỗi việc trong "danh sách việc còn lại" có tên file đầu ra và vừa một buổi. Cả 4 buổi tuần 20 dành cho README, báo cáo, demo và cổng 5 | Còn một vòng LoRA chưa train, còn chờ dữ liệu, hoặc bản cuối chưa chạy thử trên máy ở công ty | Thu hẹp: chốt bản cuối là dòng `Giữ` hiện có, không mở vòng mới |

### Quyết định sau review

| Quyết định | Khi nào | Việc tiếp theo |
| --- | --- | --- |
| **Tiếp tục** | `check_week19.py` báo đạt mọi mục, hoặc chỉ hỏng mục ghi chép (thiếu file, số chép sai, thiếu bảng lỗi) và đã sửa trong buổi 4. Không câu hỏi nào dẫn tới "Thu hẹp" hay "Quay về" | Bản cuối là dòng `Giữ` cuối cùng. Ghi "duyệt giữa kỳ, ngày …" vào nhật ký thay đổi đề cương. Tuần 20 dùng nguyên `EXPERIMENTS.md` và `runs/` |
| **Thu hẹp** | Rơi vào "cần sửa" ở câu 2, 4, 6, 8, 10, hoặc câu 9 mà không sửa được trong buổi. Phép đo vẫn tin được, chỉ có một phần hệ thống không đáng giữ hoặc không kịp | Bỏ thành phần không có đóng góp, đắt quá hoặc chưa xong. Bản cuối là dòng `Giữ` hay dòng `abl_` không có thành phần đó, vì nó đã có số đo. Ghi lý do vào nhật ký thay đổi của `PROPOSAL.md`. Không chạy vòng mới |
| **Quay về baseline mạnh hơn** | Rơi vào "cần sửa" ở câu 3 hoặc câu 7. Hoặc hash bộ test đã đổi mà không có dòng eval-v1.1 trong nhật ký, nên không biết vòng nào đo trên bộ nào | Bản cuối là baseline mạnh nhất đã đo trên bộ test đúng hash. Các vòng tuần 19 vào `REPORT` như kết quả âm có số đo, đúng tinh thần câu 9 khi duyệt đề cương tuần 18. Hash đổi thì `git checkout` lại file test và chạy lại baseline với run\_id mới. Thời gian lấy từ buổi 4 tuần 19, không lấy từ tuần 20 |

Thu hẹp hay quay về không phải là trượt. Một dòng `Bỏ` có số đo rõ ràng vẫn là kết quả được tính ở tiêu chí đo lường có kỷ luật. Thứ làm mất điểm là con số không khớp với `runs/`, và đó chính là việc `check_week19.py` bắt.
