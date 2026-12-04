# Tuần 2 — Đại số tuyến tính

## Tổng quan tuần 2

Một LLM như Claude hay GPT-5.5, khi bóc hết lớp vỏ, gần như chỉ là một chuỗi phép nhân ma trận nối nhau. Hơn 90% thời gian tính của một lần sinh token nằm trong các phép `@`. Tuần này bạn học đúng thứ đó: nhân ma trận nghĩa là gì, tốn bao nhiêu phép tính, và shape của từng tensor đi qua mạng thay đổi ra sao.

Tuần này không có chứng minh. Bạn không tính định thức bằng tay, không học hạng ma trận theo kiểu giáo trình. Bạn cần hai kỹ năng: **nhìn** phép nhân ma trận như một phép biến đổi hình học, và **đọc** shape nhanh, chính xác.

### Mục tiêu đo được

Cuối tuần, bạn làm được những việc sau mà không mở tài liệu:

1. Cho ma trận 2×2 bất kỳ, nói ngay vector (1, 0) và (0, 1) đi đâu, và phác hoạ lưới sau biến đổi.
2. Tính tay tích của hai ma trận 2×2 theo cả ba cách nhìn (hàng·cột, tổ hợp cột, ghép biến đổi), ra cùng kết quả.
3. Đếm đúng số phép nhân của (m×n)(n×p) và ước lượng FLOPs của một lớp `Linear` trên một batch token.
4. Viết `matmul` bằng 3 vòng for, khớp với `@` (sai lệch < 1e-9) và giải thích vì sao `@` nhanh hơn hàng trăm đến hàng nghìn lần.
5. Tính cosine similarity giữa hai embedding bằng tay và bằng NumPy.
6. Viết ra toàn bộ chuỗi shape của một lớp multi-head attention, từ (B, T, C) đến (B, T, C), và kiểm chứng bằng PyTorch.

### Kiến thức cần có

Từ **tuần 1** (Python và công cụ): list, hàm, vòng for; `np.array`, `reshape`, cắt lát, broadcasting, `sum(axis=...)`; repo Git `ai-roadmap` đã có `week01/`. Nếu bạn còn lúng túng với câu "cộng ma trận (100, 3) với vector (3,) thì xảy ra gì", hãy ôn lại mục broadcasting của tuần 1 trước buổi 3.

Toán phổ thông đủ dùng: cộng, nhân, căn bậc hai, sin/cos của góc 90° và 30°. Không cần biết gì về ma trận trước đó.

PyTorch chính thức được dạy ở tuần 6. Tuần này bạn chỉ dùng vài lệnh: `torch.randn`, `@`, `.shape`, `.transpose`, `nn.Linear`. Phần lab có lệnh cài đặt.

### Bản đồ khái niệm

| Khái niệm | Học ở | Dùng lại ở đâu |
| --- | --- | --- |
| Vector, tổ hợp tuyến tính | Bài giảng 1 | Embedding token (tuần 7), residual stream (chặng 2) |
| Ma trận = phép biến đổi | Bài giảng 1 | Mọi lớp `Linear`; trực giác cho LoRA (tuần 13) |
| Ba cách nhìn phép nhân ma trận | Bài giảng 1 | Đọc code attention, viết kernel matmul (tuần CUDA) |
| Lớp Linear y = xWᵀ + b | Bài giảng 1 | MLP (tuần 6), Q/K/V/O và FFN trong Transformer |
| FLOPs của matmul | Bài giảng 1 | Ước lượng tốc độ train/inference trên RTX 5060 và M3 |
| Tích vô hướng, chuẩn L2 | Bài giảng 2 | Điểm attention QKᵀ; chuẩn hoá RMSNorm |
| Cosine similarity | Bài giảng 2 | Tìm kiếm embedding, RAG, đánh giá biểu diễn |
| Chuyển vị, batch matmul, broadcasting | Bài giảng 2 | Mọi code Transformer có tensor 3–4 chiều |
| Chuỗi shape attention | Bài giảng 2 | Tự viết GPT nhỏ (chặng 2), KV cache (chặng 3) |
| SVD / low-rank (trực giác) | Bài giảng 2 | LoRA, nén model (tuần 13) |

### Lịch 4 buổi

| Buổi | Nội dung | Nguồn chính | Sản phẩm | Giờ |
| --- | --- | --- | --- | --- |
| 1 | Vector, tổ hợp tuyến tính, ma trận là phép biến đổi | [3Blue1Brown — Essence of Linear Algebra](https://www.youtube.com/playlist?list=PLZHQObOWTQDPD3MizzM2xVFitgF8hE_ab) chương 1–3 (\~35 phút, xem 2 lần); Bài giảng 1 mục 1–3 | `grid_transform.py` + ảnh lưới trước/sau cho quay, co giãn, trượt | 3 |
| 2 | Nhân ma trận = ghép biến đổi; tích vô hướng; chi phí FLOPs | 3B1B chương 4 và chương 9; Bài giảng 1 mục 4–6, Bài giảng 2 mục 1 | `matmul_loops.py`: 3 vòng for so với `@` trên 300×300, bảng thời gian | 3 |
| 3 | Tensor nhiều chiều, batch matmul, shape trong attention | [d2l.ai mục 2.1](https://d2l.ai/chapter_preliminaries/ndarray.html) và [2.3](https://d2l.ai/chapter_preliminaries/linear-algebra.html) (đọc code, bỏ chứng minh); Bài giảng 2 mục 2–6 | `check_shapes.py`: dự đoán shape rồi kiểm bằng PyTorch | 3 |
| 4 | Ôn; chương 14 (vector riêng) tuỳ chọn | Ghi chú của bạn; Bài tập và Câu hỏi tự kiểm tra trong tab này | Làm hết bài tập, tự kiểm tra, commit `week02/` kèm README | 3 |

Gợi ý chia giờ mỗi buổi: 45–60 phút xem/đọc nguồn chính, 45 phút đọc bài giảng tương ứng trong tab này, phần còn lại làm lab. Xem video 3B1B lần hai sau khi đọc bài giảng thường "vỡ" ra nhiều hơn lần đầu.

### Máy dùng tuần này

Mọi thứ tuần này chạy trên **CPU**, máy nào cũng được: PC (Ryzen 5 4600G) hoặc MacBook Air M3. Ma trận nhỏ nên không cần GPU. Phần ước lượng tốc độ trên RTX 5060 chỉ là tính trên giấy để bạn có cảm giác về con số.

### Cuối tuần trả lời được

- Nhân ma trận (m×n) với (n×p) tốn bao nhiêu phép nhân?
- Tích vô hướng của hai vector đo điều gì; khi nào bằng 0?
- Vì sao có thể coi một từ là một vector, và "hai từ gần nghĩa" nghĩa là gì trong không gian đó?

## Bài giảng 1 — Vector, ma trận và phép nhân ma trận

Bài giảng này đi kèm 3Blue1Brown chương 1–4. Video cho bạn hình ảnh động; bài giảng cho con số cụ thể, code và liên hệ với LLM. Toàn bộ code dưới đây chạy trên CPU với NumPy, trừ chỗ ghi rõ PyTorch.

### 1. Vector: mũi tên và danh sách số

**Vì sao cần.** Máy tính không hiểu chữ "vua". Nó chỉ tính toán được trên số. Trong mọi LLM, mỗi token được đổi thành một vector gồm vài nghìn số. Ví dụ Llama 3 8B dùng vector 4.096 số; con số này của Claude, Gemini, GPT-5.5 không được công bố.

**Trực giác.** Có hai cách nhìn cùng một vector. Nhà vật lý thấy một mũi tên xuất phát từ gốc toạ độ. Lập trình viên thấy một danh sách số có thứ tự. Vector (3, 2) là mũi tên "đi phải 3, đi lên 2". Cũng có thể là hồ sơ một căn nhà: (diện tích, số phòng ngủ).

Hai phép toán cơ bản:

- **Cộng hai vector**: nối đuôi mũi tên thứ hai vào đầu mũi tên thứ nhất. Về số: cộng từng thành phần.
- **Nhân với một số** (co giãn): kéo dài hoặc thu ngắn mũi tên; số âm thì đảo chiều.

**Ví dụ tính tay.** Cho v = (3, 2), w = (1, −1).

- v + w = (3 + 1, 2 + (−1)) = (4, 1).
- 2v = (2·3, 2·2) = (6, 4).
- 2v − 3w = (6 − 3, 4 − (−3)) = (3, 7).

**Công thức.** Với vector n chiều:

```latex
\mathbf{v} + \mathbf{w} = (v_1 + w_1,\ v_2 + w_2,\ \dots,\ v_n + w_n), \qquad c\,\mathbf{v} = (c v_1,\ c v_2,\ \dots,\ c v_n)
```

**Code.**

```python
import numpy as np

# Vector là mảng 1 chiều
v = np.array([3, 2])
w = np.array([1, -1])

print("v + w   =", v + w)        # cộng từng thành phần
print("2 * v   =", 2 * v)        # co giãn
print("2v - 3w =", 2 * v - 3 * w)  # tổ hợp tuyến tính

# Vector cơ sở i, j
i_hat = np.array([1, 0])
j_hat = np.array([0, 1])
print("3i + 2j =", 3 * i_hat + 2 * j_hat)  # chính là v
```

Kết quả kỳ vọng:

```bash
v + w   = [4 1]
2 * v   = [6 4]
2v - 3w = [3 7]
3i + 2j = [3 2]
```

**Liên hệ LLM.** Trong Transformer, mỗi token mang một vector gọi là *residual stream*. Mỗi lớp attention và MLP tính ra một vector "điều chỉnh" rồi **cộng** vào đó. Phép cộng vector bạn vừa làm là phép toán xảy ra hàng trăm lần cho mỗi token sinh ra.

### 2. Tổ hợp tuyến tính và vector cơ sở

**Vì sao cần.** Đây là chìa khoá để hiểu ma trận. Nếu biết một phép biến đổi làm gì với vài vector cơ sở, bạn biết nó làm gì với mọi vector.

**Trực giác.** Trong mặt phẳng có hai mũi tên đơn vị đặc biệt: **i** = (1, 0) hướng sang phải, **j** = (0, 1) hướng lên trên. Vector (3, 2) thật ra là công thức nấu ăn: "lấy 3 phần **i**, cộng 2 phần **j**". Toạ độ chính là các hệ số.

**Tổ hợp tuyến tính** của các vector là tổng có hệ số của chúng: a·u + b·w. Tập mọi tổ hợp có thể có gọi là *span*. Hai vector không cùng phương trong mặt phẳng span ra cả mặt phẳng. Hai vector cùng phương chỉ span ra một đường thẳng.

**Ví dụ tính tay.** Với u = (1, 1) và w = (1, −1), tìm a, b sao cho a·u + b·w = (3, 1).

- Thành phần thứ nhất: a + b = 3.
- Thành phần thứ hai: a − b = 1.
- Cộng hai phương trình: 2a = 4, nên a = 2, b = 1.
- Kiểm tra: 2·(1, 1) + 1·(1, −1) = (3, 1). Đúng.

Vậy (3, 1) có "toạ độ" (2, 1) nếu ta dùng cặp u, w làm cơ sở. Cùng một mũi tên, khác cơ sở thì khác toạ độ.

**Công thức.**

```latex
\mathbf{v} = c_1 \mathbf{u}_1 + c_2 \mathbf{u}_2 + \dots + c_k \mathbf{u}_k
```

**Liên hệ LLM.** Đầu ra của attention cho mỗi token là một tổ hợp tuyến tính của các vector value, với hệ số là trọng số attention (Bài giảng 2 mục 6 tính tay đúng điều này). Ngoài ra, nhiều nghiên cứu interpretability của Anthropic mô tả vector bên trong model như tổ hợp tuyến tính của các "hướng đặc trưng" (feature direction).

### 3. Ma trận là một phép biến đổi

**Vì sao cần.** Mỗi lớp `Linear` trong mạng nơ-ron là một ma trận. Hiểu ma trận như một bảng số thì không giúp gì. Hiểu nó như một phép "bóp méo không gian" thì bạn đoán được nó làm gì.

**Trực giác.** Hãy tưởng tượng mặt phẳng là tờ giấy kẻ ô. Phép biến đổi tuyến tính kéo, xoay, nghiêng tờ giấy, nhưng giữ hai điều kiện: gốc toạ độ đứng yên, và các đường kẻ vẫn thẳng, song song, cách đều. Vì vậy chỉ cần biết **i** và **j** đi đâu là biết cả tờ giấy đi đâu.

Quy ước vàng: **cột 1 của ma trận là nơi i đến, cột 2 là nơi j đến.**

**Ví dụ tính tay.** Cho A có cột 1 = (2, 1), cột 2 = (−1, 1). Tính A·v với v = (3, 2).

- v = 3**i** + 2**j**. Sau biến đổi, v thành 3·(nơi **i** đến) + 2·(nơi **j** đến).
- = 3·(2, 1) + 2·(−1, 1) = (6, 3) + (−2, 2) = (4, 5).
- Theo cách "hàng nhân cột": hàng 1 của A là (2, −1), nên 2·3 + (−1)·2 = 4. Hàng 2 là (1, 1), nên 1·3 + 1·2 = 5. Cùng kết quả.

**Công thức.**

```latex
\begin{bmatrix} a & b \\ c & d \end{bmatrix} \begin{bmatrix} x \\ y \end{bmatrix} = x \begin{bmatrix} a \\ c \end{bmatrix} + y \begin{bmatrix} b \\ d \end{bmatrix} = \begin{bmatrix} a x + b y \\ c x + d y \end{bmatrix}
```

Ba phép biến đổi bạn sẽ vẽ trong lab:

| Phép biến đổi | Ma trận (viết theo hàng) | i đi đâu | j đi đâu | Hình ảnh |
| --- | --- | --- | --- | --- |
| Quay góc θ | \[\[cos θ, −sin θ\], \[sin θ, cos θ\]\] | (cos θ, sin θ) | (−sin θ, cos θ) | Lưới xoay, giữ nguyên hình dạng |
| Co giãn (2, 0,5) | \[\[2, 0\], \[0, 0,5\]\] | (2, 0) | (0; 0,5) | Kéo dài ngang, ép dẹt dọc |
| Trượt (shear) k = 1 | \[\[1, 1\], \[0, 1\]\] | (1, 0) | (1, 1) | Đẩy các hàng trên lệch sang phải |

**Code.**

```python
import numpy as np

# Ma trận A: cột 1 = nơi i đến, cột 2 = nơi j đến
A = np.array([[2, -1],
              [1,  1]])
v = np.array([3, 2])

# Cách 1: tổ hợp tuyến tính các cột
c = 3 * A[:, 0] + 2 * A[:, 1]
# Cách 2: toán tử @ của NumPy
d = A @ v
print("tổ hợp cột:", c)
print("A @ v     :", d)

# Ba phép biến đổi cơ bản
theta = np.pi / 2
R = np.array([[np.cos(theta), -np.sin(theta)],
              [np.sin(theta),  np.cos(theta)]])   # quay 90°
S = np.array([[2, 0],
              [0, 0.5]])                           # giãn x2 theo x, co 1/2 theo y
H = np.array([[1, 1],
              [0, 1]])                             # trượt (shear)
for name, M in [("quay", R), ("co giãn", S), ("trượt", H)]:
    print(f"{name:8s}: (1,0) -> {np.round(M @ [1, 0], 3)}, (0,1) -> {np.round(M @ [0, 1], 3)}")
```

Kết quả kỳ vọng:

```bash
tổ hợp cột: [4 5]
A @ v     : [4 5]
quay    : (1,0) -> [0. 1.], (0,1) -> [-1.  0.]
co giãn : (1,0) -> [2. 0.], (0,1) -> [0.  0.5]
trượt   : (1,0) -> [1 0], (0,1) -> [1 1]
```

Một chi tiết thú vị: cả ba ma trận trên đều giữ nguyên diện tích. Quay không đổi diện tích; co giãn nhân 2 rồi nhân 0,5; trượt chỉ làm nghiêng ô vuông thành hình bình hành cùng đáy, cùng chiều cao. Hệ số thay đổi diện tích chính là định thức (3B1B chương 6). Tuần này bạn không cần tính nó.

**Liên hệ LLM.** Một ma trận trọng số 4.096×4.096 cũng là phép biến đổi như vậy, chỉ là trong không gian 4.096 chiều. Train model chính là đi tìm những phép biến đổi khiến token "đúng" nằm ở chỗ dễ dự đoán. Riêng phép quay còn xuất hiện nguyên dạng trong RoPE: Llama, Qwen và nhiều model mở quay từng cặp toạ độ của query/key một góc tỉ lệ với vị trí token.

### 4. Ba cách nhìn phép nhân ma trận

**Vì sao cần.** Cùng một phép `A @ B`, mỗi cách nhìn hữu ích cho một việc khác. Cách 1 để tính tay và viết kernel. Cách 2 để hiểu đầu ra attention. Cách 3 để hiểu vì sao xếp chồng nhiều lớp lại có ý nghĩa.

**Quy tắc shape.** (m×n) nhân (n×p) cho (m×p). Hai số "bên trong" phải bằng nhau và biến mất; hai số "bên ngoài" còn lại. Ví dụ (2×3)(3×4) → (2×4); còn (2×3)(2×3) thì không nhân được.

**Ví dụ tính tay.** A = \[\[1, 2\], \[3, 4\]\], B = \[\[5, 6\], \[7, 8\]\] (viết theo hàng). Tính C = AB.

*Cách nhìn 1 — hàng · cột.* Phần tử C\[i, j\] là tích vô hướng của hàng i của A với cột j của B.

- C\[1,1\] = (1, 2)·(5, 7) = 5 + 14 = 19.
- C\[1,2\] = (1, 2)·(6, 8) = 6 + 16 = 22.
- C\[2,1\] = (3, 4)·(5, 7) = 15 + 28 = 43.
- C\[2,2\] = (3, 4)·(6, 8) = 18 + 32 = 50.

*Cách nhìn 2 — tổ hợp tuyến tính các cột.* Cột j của C là tổ hợp các cột của A, hệ số lấy từ cột j của B.

- Cột 1 của B là (5, 7): 5·(1, 3) + 7·(2, 4) = (5 + 14, 15 + 28) = (19, 43).
- Cột 2 của B là (6, 8): 6·(1, 3) + 8·(2, 4) = (6 + 16, 18 + 32) = (22, 50).

*Cách nhìn 3 — ghép biến đổi.* AB là "áp B trước, rồi áp A". Thử với v = (1, −1):

- Bv = (5 − 6, 7 − 8) = (−1, −1).
- A(Bv) = (1·(−1) + 2·(−1), 3·(−1) + 4·(−1)) = (−3, −7).
- (AB)v = (19 − 22, 43 − 50) = (−3, −7). Khớp.

Vì AB đọc từ phải sang trái, **thứ tự quan trọng**: nói chung AB ≠ BA. Quay 90° rồi trượt khác với trượt rồi quay.

```mermaid
flowchart LR
    v["v = (1, -1)"] -->|"áp B"| Bv["Bv = (-1, -1)"]
    Bv -->|"áp A"| ABv["A(Bv) = (-3, -7)"]
    v -->|"áp AB một lần"| ABv
```

**Công thức.**

```latex
C_{ij} = \sum_{k=1}^{n} A_{ik} B_{kj}, \qquad A \in \mathbb{R}^{m \times n},\ B \in \mathbb{R}^{n \times p},\ C \in \mathbb{R}^{m \times p}
```

**Code.**

```python
import numpy as np

A = np.array([[1, 2],
              [3, 4]])
B = np.array([[5, 6],
              [7, 8]])

# Cách nhìn 1: phần tử (i, j) = hàng i của A · cột j của B
C1 = np.zeros((2, 2), dtype=int)
for i in range(2):
    for j in range(2):
        C1[i, j] = A[i, :] @ B[:, j]

# Cách nhìn 2: cột j của C = tổ hợp các cột của A, hệ số lấy từ cột j của B
C2 = np.zeros((2, 2), dtype=int)
for j in range(2):
    C2[:, j] = B[0, j] * A[:, 0] + B[1, j] * A[:, 1]

# Cách nhìn 3: ghép biến đổi — áp B trước rồi A, cho từng vector
v = np.array([1, -1])
print("C1 =\n", C1)
print("C2 bằng C1?", np.array_equal(C1, C2))
print("A(Bv) =", A @ (B @ v), " (AB)v =", (A @ B) @ v)

# Thứ tự quan trọng: quay 90° rồi trượt khác trượt rồi quay
R = np.array([[0, -1], [1, 0]])
H = np.array([[1, 1], [0, 1]])
print("H @ R (quay trước) =\n", H @ R)
print("R @ H (trượt trước) =\n", R @ H)
```

Kết quả kỳ vọng:

```bash
C1 =
 [[19 22]
 [43 50]]
C2 bằng C1? True
A(Bv) = [-3 -7]  (AB)v = [-3 -7]
H @ R (quay trước) =
 [[ 1 -1]
 [ 1  0]]
R @ H (trượt trước) =
 [[ 0 -1]
 [ 1  1]]
```

**Liên hệ LLM.** Cách nhìn 3 giải thích vì sao mạng cần *hàm kích hoạt* (ReLU, GELU, SwiGLU). Hai lớp Linear liên tiếp không có gì ở giữa chỉ bằng **một** ma trận W₂W₁. Xếp 100 lớp như vậy vẫn chỉ là một phép biến đổi tuyến tính. Hàm phi tuyến xen giữa phá vỡ điều này, cho mạng "uốn cong" không gian.

### 5. Lớp Linear trong mạng nơ-ron: y = xWᵀ + b

**Vì sao cần.** Đây là khối xây dựng chính của mọi LLM. Trong một block Transformer cổ điển có ít nhất 6 lớp Linear: Q, K, V, O của attention và hai lớp của MLP (SwiGLU dùng ba).

**Trực giác.** 3B1B viết y = Ax với x là vector **cột**. Trong code deep learning, dữ liệu lại được xếp theo **hàng**: mỗi hàng là một token (hoặc một mẫu). Batch 4 token, mỗi token 3 đặc trưng, là ma trận X shape (4, 3). PyTorch lưu trọng số của `nn.Linear(in_features, out_features)` với shape **(out, in)**. Vì vậy công thức có Wᵀ: (4, 3) @ (3, 2) → (4, 2).

Hai cách viết cùng một phép toán: y = Wx (vector cột, kiểu 3B1B) và y = xWᵀ (vector hàng, kiểu PyTorch). Chuyển vị (ᵀ) lật hàng thành cột; Bài giảng 2 nói kỹ hơn.

**Ví dụ tính tay.** Lớp Linear(3 → 2) với W = \[\[1, 0, −1\], \[2, 1, 0\]\] (shape (2, 3)), b = (0,5; −1). Token x = (1, 2, 3).

- Đầu ra thứ nhất = hàng 1 của W · x + b₁ = (1·1 + 0·2 + (−1)·3) + 0,5 = −2 + 0,5 = −1,5.
- Đầu ra thứ hai = hàng 2 của W · x + b₂ = (2·1 + 1·2 + 0·3) − 1 = 4 − 1 = 3.
- y = (−1,5; 3). Mỗi hàng của W là một "nơ-ron": nó chấm điểm đầu vào bằng một tích vô hướng.

**Công thức.**

```latex
Y = X W^{\top} + \mathbf{b}, \qquad X \in \mathbb{R}^{N \times d_{in}},\ W \in \mathbb{R}^{d_{out} \times d_{in}},\ \mathbf{b} \in \mathbb{R}^{d_{out}},\ Y \in \mathbb{R}^{N \times d_{out}}
```

**Code (NumPy).**

```python
import numpy as np

# Một token có 3 đặc trưng; lớp Linear(3 -> 2)
x = np.array([[1.0, 2.0, 3.0]])          # shape (1, 3): 1 hàng = 1 token
W = np.array([[1.0, 0.0, -1.0],
              [2.0, 1.0,  0.0]])        # shape (2, 3) = (out, in) — giống PyTorch
b = np.array([0.5, -1.0])               # shape (2,)

y = x @ W.T + b                         # (1,3) @ (3,2) -> (1,2), rồi cộng b
print("y =", y, "shape", y.shape)

# Cả batch 4 token cùng lúc: chỉ là thêm hàng
X = np.array([[1.0, 2.0, 3.0],
              [0.0, 0.0, 0.0],
              [1.0, 1.0, 1.0],
              [-1.0, 0.0, 2.0]])        # (4, 3)
Y = X @ W.T + b                         # (4, 2): b được "phát" (broadcast) cho mọi hàng
print(Y)
```

Kết quả kỳ vọng:

```bash
y = [[-1.5  3. ]] shape (1, 2)
[[-1.5  3. ]
 [ 0.5 -1. ]
 [ 0.5  2. ]
 [-2.5 -3. ]]
```

Hàng thứ hai cho thấy vai trò của b: đầu vào toàn số 0 thì đầu ra chính là b. Không có b, phép biến đổi luôn giữ gốc toạ độ đứng yên.

**Code (PyTorch — kiểm tra quy ước shape).** Cài PyTorch theo bước 0 của lab trước khi chạy.

```python
import torch
import torch.nn as nn

lin = nn.Linear(3, 2)               # in_features=3, out_features=2
print(lin.weight.shape)             # (out, in)
print(lin.bias.shape)

with torch.no_grad():               # gán trọng số giống ví dụ tính tay
    lin.weight.copy_(torch.tensor([[1., 0., -1.], [2., 1., 0.]]))
    lin.bias.copy_(torch.tensor([0.5, -1.0]))

x = torch.tensor([[1., 2., 3.]])
print(lin(x))
print(torch.allclose(lin(x), x @ lin.weight.T + lin.bias))
```

Kết quả kỳ vọng:

```bash
torch.Size([2, 3])
torch.Size([2])
tensor([[-1.5000,  3.0000]], grad_fn=<AddmmBackward0>)
True
```

**Liên hệ LLM.** Trong GPT-2 small, mỗi token là vector 768 chiều, và lớp đầu của MLP là Linear(768 → 3.072). Với batch 8 câu × 1.024 token, X có shape (8, 1024, 768). PyTorch áp cùng một W cho mọi token: (8, 1024, 768) @ (768, 3072) → (8, 1024, 3072). Phần lớn tham số của LLM nằm trong các W như vậy.

### 6. Chi phí: đếm phép nhân và FLOPs

**Vì sao cần.** Khi các lab nói "train tốn 10²⁵ FLOPs" hay "model này chạy được 40 token/giây", con số đó đến từ việc đếm phép nhân ma trận. Bạn sẽ dùng cách đếm này để ước lượng thời gian train trên RTX 5060.

**Trực giác.** Kết quả (m×p) có m·p ô. Mỗi ô là một tích vô hướng dài n: n phép nhân và n − 1 phép cộng. Vậy tổng là m·n·p phép nhân. Người ta gộp "nhân rồi cộng" thành 2 FLOP (floating-point operation), nên chi phí ≈ 2mnp FLOPs.

**Ví dụ tính tay 1.** (2×3)(3×4):

- Kết quả có 2·4 = 8 ô.
- Mỗi ô: 3 phép nhân, 2 phép cộng.
- Tổng: 24 phép nhân và 16 phép cộng = 40 phép tính. Công thức xấp xỉ 2mnp = 48 (hơi dư, không sao với ma trận lớn).

**Ví dụ tính tay 2.** Một lớp Linear(4.096 → 4.096), batch 2.048 token:

- X shape (2048, 4096), Wᵀ shape (4096, 4096).
- FLOPs = 2 × 2.048 × 4.096 × 4.096 = 68.719.476.736 ≈ 68,7 GFLOP.
- RTX 5060 có 3.840 CUDA core, xung boost khoảng 2,5 GHz. Mỗi core làm 1 phép FMA (= 2 FLOP) mỗi chu kỳ. Đỉnh FP32 lý thuyết ≈ 3.840 × 2 × 2,5·10⁹ ≈ 19 TFLOPS. Đây là **ước tính**.
- Thời gian tối thiểu ≈ 68,7·10⁹ / 19·10¹² ≈ 3,6 ms. Thực tế thường đạt 50–80% đỉnh, tức khoảng 4,5–7 ms (ước tính). Dùng BF16 với Tensor Core sẽ nhanh hơn nhiều; tuần CUDA sẽ đo thật.

**Công thức.**

```latex
\text{số phép nhân}(m \times n)(n \times p) = m n p, \qquad \text{FLOPs} \approx 2 m n p
```

Hệ quả rất hay dùng: forward một token qua model có N tham số tốn khoảng 2N FLOPs. Lý do: mỗi tham số là một phần tử của một W, tham gia đúng một phép nhân–cộng cho mỗi token. Model 7B cần khoảng 14 GFLOP cho mỗi token sinh ra (bỏ qua phần attention phụ thuộc độ dài ngữ cảnh).

**Code — đo tốc độ thật trên CPU của bạn.**

```python
import numpy as np, time

def flops_matmul(m, n, p):
    # m*p phần tử, mỗi phần tử n phép nhân + (n-1) phép cộng ≈ 2n
    return 2 * m * n * p

rng = np.random.default_rng(0)
for N in [256, 512, 1024, 2048]:
    A = rng.standard_normal((N, N), dtype=np.float32)
    B = rng.standard_normal((N, N), dtype=np.float32)
    A @ B                                   # chạy nháp (warm-up)
    t0 = time.perf_counter()
    for _ in range(5):
        A @ B
    t = (time.perf_counter() - t0) / 5
    gflops = flops_matmul(N, N, N) / t / 1e9
    print(f"N={N:5d}  thời gian={t*1e3:8.2f} ms  ~{gflops:6.1f} GFLOP/s")
```

Kết quả khi chạy thử trên một máy chủ 2 nhân (con số của bạn sẽ khác):

```bash
N=  256  thời gian=    0.31 ms  ~ 109.7 GFLOP/s
N=  512  thời gian=    2.17 ms  ~ 123.5 GFLOP/s
N= 1024  thời gian=   15.96 ms  ~ 134.6 GFLOP/s
N= 2048  thời gian=  108.82 ms  ~ 157.9 GFLOP/s
```

Thời gian tăng khoảng 7–8 lần mỗi khi N gấp đôi, gần với tỉ lệ 2³ = 8 mà N³ dự đoán. Trên Ryzen 5 4600G (6 lõi, AVX2) bạn có thể thấy vài trăm GFLOP/s; trên M3, NumPy thường dùng thư viện Accelerate nên cũng ở mức tương tự hoặc cao hơn. Hãy ghi số thật vào README.

**Liên hệ LLM.** Luật scaling (Kaplan 2020, Chinchilla 2022) đều đo tài nguyên bằng FLOPs, với xấp xỉ train ≈ 6 × số tham số × số token. Số 6 gồm 2 của forward và 4 của backward. Bạn sẽ gặp lại công thức này ở chặng 3.

### Hiểu lầm thường gặp

- **"AB = BA như nhân số thường."** Sai. Ma trận là phép biến đổi, và thứ tự thực hiện quan trọng. Thậm chí AB tính được nhưng BA có thể sai shape.
- **"`A * B` là nhân ma trận."** Trong NumPy và PyTorch, `*` là nhân **từng phần tử** (cùng shape hoặc broadcast). Nhân ma trận là `@` hay `np.matmul` / `torch.matmul`.
- **"`nn.Linear(3, 2).weight` có shape (3, 2)."** Sai: shape là (2, 3) = (out, in). Đó là lý do công thức có Wᵀ.
- **"Ma trận chỉ là bảng số để lưu dữ liệu."** Ma trận dữ liệu X thì đúng là bảng; nhưng ma trận trọng số W nên được nhìn như phép biến đổi. Nhầm hai vai trò này khiến bạn không hiểu vì sao cần chuyển vị.

## Bài giảng 2 — Tích vô hướng, embedding và shape trong attention

Bài giảng 1 cho bạn phép nhân ma trận. Bài này cho bạn công cụ để đọc code Transformer: tích vô hướng đo độ giống nhau, và kỷ luật đọc shape trên tensor 3–4 chiều. Đi kèm 3B1B chương 9 và d2l.ai mục 2.1, 2.3.

### 1. Tích vô hướng (dot product)

**Vì sao cần.** Attention quyết định token nào "nhìn" token nào bằng cách tính tích vô hướng giữa query và key. Mỗi lớp attention của một LLM tính hàng triệu tích vô hướng như vậy.

**Trực giác.** Tích vô hướng trả lời câu hỏi: "hai mũi tên cùng hướng đến mức nào, nhân với độ dài của chúng".

- Cùng hướng: số dương lớn.
- Vuông góc: bằng 0, hai vector "không liên quan".
- Ngược hướng: số âm.

Hình dung chiếu bóng: chiếu w lên đường thẳng chứa v, lấy độ dài bóng nhân độ dài v. Đó là nội dung chính của 3B1B chương 9.

**Ví dụ tính tay 1.** a = (1, 2, 3), b = (4, −5, 6).

- Nhân từng cặp: 1·4 = 4; 2·(−5) = −10; 3·6 = 18.
- Cộng lại: 4 − 10 + 18 = 12.

**Ví dụ tính tay 2 (vuông góc).** u = (2, 1), w = (−1, 2): 2·(−1) + 1·2 = −2 + 2 = 0. Vẽ ra giấy, bạn sẽ thấy w chính là u quay 90°.

**Công thức.** Định nghĩa đại số và ý nghĩa hình học (θ là góc giữa hai vector):

```latex
\mathbf{a} \cdot \mathbf{b} = \sum_{i=1}^{n} a_i b_i = \lVert \mathbf{a} \rVert \, \lVert \mathbf{b} \rVert \cos\theta
```

**Code.**

```python
import numpy as np

a = np.array([1.0, 2.0, 3.0])
b = np.array([4.0, -5.0, 6.0])
print("a·b     =", a @ b)                 # 1*4 + 2*(-5) + 3*6
print("|a|     =", np.linalg.norm(a))     # căn(1+4+9)
print("a·a     =", a @ a, "= |a|^2")

# Hai vector vuông góc: tích vô hướng = 0
u = np.array([2.0, 1.0])
w = np.array([-1.0, 2.0])
print("u·w     =", u @ w)
```

Kết quả kỳ vọng:

```bash
a·b     = 12.0
|a|     = 3.7416573867739413
a·a     = 14.0 = |a|^2
u·w     = 0.0
```

**Liên hệ LLM.** Điểm attention của token i dành cho token j là qᵢ·kⱼ. Mỗi phần tử của một phép nhân ma trận (cách nhìn 1 ở Bài giảng 1) cũng là một tích vô hướng. Vậy "GPU nhân ma trận nhanh" nghĩa là "GPU tính hàng tỷ tích vô hướng mỗi giây".

### 2. Chuẩn L2 và vector đơn vị

**Vì sao cần.** Tích vô hướng trộn lẫn hai thứ: hướng và độ dài. Muốn so hướng thuần tuý, ta cần đo và loại bỏ độ dài. Mọi LLM hiện đại cũng chuẩn hoá độ lớn vector ở mỗi lớp để việc train không bị nổ số.

**Trực giác.** Chuẩn L2 (ký hiệu ‖v‖) là độ dài mũi tên theo định lý Pythagoras, mở rộng ra n chiều. Chia vector cho chuẩn của nó ta được **vector đơn vị**: cùng hướng, độ dài 1.

**Ví dụ tính tay.** v = (3, 4).

- ‖v‖ = √(3² + 4²) = √25 = 5.
- Vector đơn vị: v / 5 = (0,6; 0,8). Kiểm tra: 0,36 + 0,64 = 1.
- Với a = (1, 2, 3) ở trên: ‖a‖ = √(1 + 4 + 9) = √14 ≈ 3,742. Chú ý a·a = 14 = ‖a‖².

**Công thức.**

```latex
\lVert \mathbf{v} \rVert_2 = \sqrt{\sum_{i=1}^{n} v_i^2} = \sqrt{\mathbf{v} \cdot \mathbf{v}}, \qquad \hat{\mathbf{v}} = \frac{\mathbf{v}}{\lVert \mathbf{v} \rVert_2}
```

**Liên hệ LLM.** Llama, Qwen, Gemma (và nhiều model mở khác) dùng **RMSNorm**: chia vector cho RMS = ‖x‖ / √n rồi nhân với một vector trọng số học được. Ví dụ x = (3, 4): RMS = √((9 + 16)/2) = √12,5 ≈ 3,536, nên x / RMS ≈ (0,849; 1,131). Kiến trúc chuẩn hoá của Claude, Gemini, GPT-5.5 không được công bố. Chuẩn L2 còn xuất hiện trong *weight decay* (tuần 5) và *gradient clipping*.

### 3. Cosine similarity: "gần nghĩa" là gì

**Vì sao cần.** Khi mỗi từ là một vector, câu hỏi "hai từ có giống nghĩa không" trở thành "hai vector có cùng hướng không". Đây là cơ sở của tìm kiếm ngữ nghĩa và RAG.

**Trực giác.** Hãy tự thiết kế một "không gian nghĩa" 4 chiều. Mỗi chiều là một thuộc tính: \[hoàng gia, nam, nữ, đồ ăn\]. Ta chấm điểm từ 0 đến 1:

| Từ | hoàng gia | nam | nữ | đồ ăn |
| --- | --- | --- | --- | --- |
| vua | 0,9 | 0,8 | 0,1 | 0,0 |
| hoàng hậu | 0,9 | 0,1 | 0,8 | 0,0 |
| táo | 0,0 | 0,1 | 0,1 | 0,9 |
| đàn ông | 0,1 | 0,9 | 0,1 | 0,0 |
| phụ nữ | 0,1 | 0,1 | 0,9 | 0,0 |

Cosine similarity là cos của góc giữa hai vector. Nó nằm trong \[−1, 1\] và không phụ thuộc độ dài. "Gần nghĩa" = góc nhỏ = cosine gần 1.

**Ví dụ tính tay 1: vua và hoàng hậu.**

- Tích vô hướng: 0,9·0,9 + 0,8·0,1 + 0,1·0,8 + 0·0 = 0,81 + 0,08 + 0,08 = 0,97.
- ‖vua‖² = 0,81 + 0,64 + 0,01 = 1,46. ‖hoàng hậu‖² cũng = 1,46.
- cos = 0,97 / (√1,46 · √1,46) = 0,97 / 1,46 ≈ 0,664.

**Ví dụ tính tay 2: vua và táo.**

- Tích vô hướng: 0 + 0,8·0,1 + 0,1·0,1 + 0 = 0,08 + 0,01 = 0,09.
- ‖táo‖ = √(0,01 + 0,01 + 0,81) = √0,83 ≈ 0,911. ‖vua‖ = √1,46 ≈ 1,208.
- cos = 0,09 / (1,208 · 0,911) ≈ 0,09 / 1,101 ≈ 0,082. Gần như vuông góc: hai từ không liên quan.

**Công thức.**

```latex
\cos(\mathbf{a}, \mathbf{b}) = \frac{\mathbf{a} \cdot \mathbf{b}}{\lVert \mathbf{a} \rVert \, \lVert \mathbf{b} \rVert} = \hat{\mathbf{a}} \cdot \hat{\mathbf{b}}
```

**Code.**

```python
import numpy as np

# Embedding đồ chơi 4 chiều, mỗi chiều có "nghĩa" do ta tự đặt:
#              [hoàng gia, nam,  nữ,  đồ ăn]
E = {
    "vua":       np.array([0.9, 0.8, 0.1, 0.0]),
    "hoàng hậu": np.array([0.9, 0.1, 0.8, 0.0]),
    "táo":       np.array([0.0, 0.1, 0.1, 0.9]),
    "đàn ông":   np.array([0.1, 0.9, 0.1, 0.0]),
    "phụ nữ":    np.array([0.1, 0.1, 0.9, 0.0]),
}

def cosine(x, y):
    return (x @ y) / (np.linalg.norm(x) * np.linalg.norm(y))

print(f"cos(vua, hoàng hậu) = {cosine(E['vua'], E['hoàng hậu']):.3f}")
print(f"cos(vua, táo)       = {cosine(E['vua'], E['táo']):.3f}")
print(f"cos(vua, đàn ông)   = {cosine(E['vua'], E['đàn ông']):.3f}")

# Phép "số học từ": vua - đàn ông + phụ nữ ≈ ?
q = E["vua"] - E["đàn ông"] + E["phụ nữ"]
print("vua - đàn ông + phụ nữ =", np.round(q, 2))
for w, v in sorted(E.items(), key=lambda kv: -cosine(q, kv[1])):
    print(f"  {w:10s} cos = {cosine(q, v):.3f}")
```

Kết quả kỳ vọng:

```bash
cos(vua, hoàng hậu) = 0.664
cos(vua, táo)       = 0.082
cos(vua, đàn ông)   = 0.745
vua - đàn ông + phụ nữ = [0.9 0.  0.9 0. ]
  hoàng hậu  cos = 0.995
  phụ nữ     cos = 0.776
  vua        cos = 0.585
  đàn ông    cos = 0.155
  táo        cos = 0.078
```

Chú ý: với embedding tự đặt này, "vua" gần "đàn ông" (0,745) hơn gần "hoàng hậu" (0,664). Độ gần phụ thuộc hoàn toàn vào các chiều ta chọn. Phép trừ "đàn ông" rồi cộng "phụ nữ" chuyển vector theo hướng "giới tính", và kết quả rơi đúng vào "hoàng hậu".

**Liên hệ LLM.** Trong model thật, không ai chấm điểm tay. Embedding được **học** trong quá trình train, và từng chiều riêng lẻ thường không có nghĩa rõ ràng. Nhưng các **hướng** thì có: word2vec (2013) đã cho thấy vua − đàn ông + phụ nữ ≈ hoàng hậu trên dữ liệu tiếng Anh thật. Các API embedding hiện nay dùng cosine similarity để tìm đoạn văn liên quan cho RAG.

### 4. Chuyển vị

**Vì sao cần.** Để tính mọi tích vô hướng giữa hai tập vector cùng lúc, ta cần "dựng đứng" một tập. Công thức attention có QKᵀ chính là vì vậy.

**Trực giác.** Chuyển vị lật ma trận qua đường chéo chính: hàng thành cột. Shape (m, n) thành (n, m). Phần tử ở hàng i, cột j đổi sang hàng j, cột i.

**Ví dụ tính tay.** E là 3 embedding ở trên (vua, hoàng hậu, táo), shape (3, 4).

- Eᵀ có shape (4, 3): mỗi **cột** là một từ.
- E @ Eᵀ có shape (3, 4)(4, 3) → (3, 3). Ô (i, j) = hàng i của E · cột j của Eᵀ = embedding i · embedding j.
- Vậy một phép nhân cho ra cả bảng 9 tích vô hướng. Nếu chuẩn hoá các hàng trước, ta được bảng cosine.

Quy tắc hay dùng: (AB)ᵀ = BᵀAᵀ. Kiểm tra bằng shape: A (2, 3), B (3, 5). AB là (2, 5), nên (AB)ᵀ là (5, 2). BᵀAᵀ là (5, 3)(3, 2) → (5, 2). Khớp; còn AᵀBᵀ = (3, 2)(5, 3) thì không nhân được.

**Công thức.**

```latex
(A^{\top})_{ij} = A_{ji}, \qquad (AB)^{\top} = B^{\top} A^{\top}
```

**Code.**

```python
import numpy as np

words = ["vua", "hoàng hậu", "táo"]
E = np.array([[0.9, 0.8, 0.1, 0.0],
              [0.9, 0.1, 0.8, 0.0],
              [0.0, 0.1, 0.1, 0.9]])           # (3 từ, 4 chiều)

En = E / np.linalg.norm(E, axis=1, keepdims=True)  # chuẩn hoá mỗi hàng về độ dài 1
S = En @ En.T                                       # (3,4) @ (4,3) -> (3,3)
print("shape E:", E.shape, " shape E.T:", E.T.shape, " shape S:", S.shape)
print(np.round(S, 3))
```

Kết quả kỳ vọng:

```bash
shape E: (3, 4)  shape E.T: (4, 3)  shape S: (3, 3)
[[1.    0.664 0.082]
 [0.664 1.    0.082]
 [0.082 0.082 1.   ]]
```

Bảng đối xứng qua đường chéo và đường chéo toàn số 1 (mỗi từ giống chính nó).

**Trong PyTorch.** Với ma trận 2 chiều dùng `x.T`. Với tensor 3–4 chiều, **luôn** dùng `x.transpose(-2, -1)` (hoặc `x.mT`) để chỉ đảo hai chiều cuối. `x.T` trên tensor nhiều chiều đảo ngược **mọi** chiều và đã bị PyTorch đánh dấu không nên dùng.

**Liên hệ LLM.** QKᵀ trong attention chính là "bảng tích vô hướng" này, giữa mọi cặp (query của token i, key của token j). Ngoài ra, nhiều model (GPT-2, Gemma) dùng chung ma trận embedding cho đầu ra: logits = h @ Eᵀ, tức tích vô hướng giữa trạng thái ẩn và mọi từ trong từ điển.

### 5. Batch matmul, broadcasting và quy tắc đọc shape

**Vì sao cần.** Code thật không nhân từng ma trận 2 chiều. Nó xử lý cả batch câu, mỗi câu nhiều token, nhiều head cùng lúc. Phần lớn lỗi khi tự viết Transformer lần đầu là lỗi shape.

**Trực giác.** Hãy coi tensor (B, T, C) là một **chồng** B ma trận, mỗi ma trận (T, C). `@` luôn làm việc trên **hai chiều cuối**. Mọi chiều phía trước là "chiều lô": phép nhân được lặp lại cho từng phần tử của lô.

Hai quy tắc của `@` (giống nhau ở NumPy và PyTorch):

1. **Hai chiều cuối** nhân theo luật ma trận: (…, n, k) @ (…, k, m) → (…, n, m). Chiều k phải bằng nhau.
2. **Các chiều lô** được broadcast như tuần 1: xếp thẳng từ phải sang trái; mỗi cặp phải bằng nhau, hoặc một bên là 1, hoặc một bên không có. Ma trận 2 chiều coi như không có chiều lô, nên được dùng chung cho cả lô.

**Ví dụ tính tay 1.** X (B=2, T=5, C=8) @ W (8, 3).

- Hai chiều cuối: (5, 8) @ (8, 3) → (5, 3).
- Chiều lô: X có (2), W không có → (2).
- Kết quả: (2, 5, 3). Cùng một W được dùng cho cả 10 token.

**Ví dụ tính tay 2.** P (2, 1, 5, 6) @ Q (4, 6, 7).

- Hai chiều cuối: (5, 6) @ (6, 7) → (5, 7).
- Chiều lô: (2, 1) và (4). Xếp từ phải: 1 với 4 → 4; 2 với "không có" → 2. Ra (2, 4).
- Kết quả: (2, 4, 5, 7).

**Quy tắc đọc shape (checklist).**

1. Đặt tên cho mọi chiều: B (batch), T (số token), C (kích thước model), h (số head), d (kích thước mỗi head), V (số từ vựng).
2. Ghi shape thành comment sau mỗi dòng code, ví dụ `# (B, T, C)`.
3. Với `@`: gạch chiều trong cùng (phải bằng nhau), giữ hai chiều ngoài, broadcast phần lô.
4. Với `reshape`: tích các chiều phải giữ nguyên (B·T·C = B·T·h·d vì C = h·d).
5. Với `sum`/`softmax(dim=...)`: biết chiều nào bị gộp hoặc chuẩn hoá.
6. Chọn các chiều **khác nhau** khi test (B=2, T=5, C=8, không phải tất cả bằng 4). Như vậy lỗi nhầm chiều sẽ lộ ra ngay.

**Code.**

```python
import numpy as np
rng = np.random.default_rng(0)

# 1) (B,T,C) @ (C,H): ma trận 2 chiều được dùng chung cho mọi phần tử batch
X = rng.standard_normal((2, 5, 8))     # B=2 câu, T=5 token, C=8 đặc trưng
W = rng.standard_normal((8, 3))        # C=8 -> H=3
print("X @ W        :", (X @ W).shape)

# 2) Batch matmul thật: hai chiều cuối nhân ma trận, các chiều đầu là "lô"
A = rng.standard_normal((2, 4, 5, 6))
B = rng.standard_normal((2, 4, 6, 7))
print("A @ B        :", (A @ B).shape)

# 3) Broadcasting ở chiều lô: (2,1,5,6) @ (4,6,7) -> (2,4,5,7)
P = rng.standard_normal((2, 1, 5, 6))
Q = rng.standard_normal((4, 6, 7))
print("P @ Q        :", (P @ Q).shape)

# 4) Sai shape -> lỗi, đọc thông báo
try:
    X @ rng.standard_normal((3, 8))
except ValueError as e:
    print("Lỗi:", e)
```

Kết quả kỳ vọng (NumPy 2.x):

```bash
X @ W        : (2, 5, 3)
A @ B        : (2, 4, 5, 7)
P @ Q        : (2, 4, 5, 7)
Lỗi: matmul: Input operand 1 has a mismatch in its core dimension 0, with gufunc signature (n?,k),(k,m?)->(n?,m?) (size 3 is different from 8)
```

Trong PyTorch, lỗi tương tự có dạng `RuntimeError: mat1 and mat2 shapes cannot be multiplied (10x8 and 3x8)`. Con số 10 là B·T = 2·5: PyTorch gộp các chiều lô lại trước khi nhân. Khi thấy lỗi này, hãy so chiều cuối của bên trái (8) với chiều đầu của bên phải (3).

**Công thức.**

```latex
(\dots, n, k) \;@\; (\dots, k, m) \;\rightarrow\; (\text{broadcast}(\dots), n, m)
```

**Liên hệ LLM.** Khi Claude hoặc Gemini xử lý nhiều yêu cầu cùng lúc, server gom chúng thành batch. Chiều B chính là số yêu cầu được xử lý song song. Batch lớn giúp GPU dùng cùng một W cho nhiều token, nên rẻ hơn trên mỗi token.

### 6. Toàn bộ chuỗi shape của một lớp attention

**Vì sao cần.** Attention là trái tim của Transformer. Chặng 2 (tuần 7–10) bạn sẽ tự viết nó. Tuần này chỉ cần theo dõi shape; ý nghĩa sâu hơn sẽ đến sau.

**Trực giác.** Mỗi token tạo ra ba vector: **query** ("tôi đang tìm gì"), **key** ("tôi chứa gì"), **value** ("nếu bạn chọn tôi, đây là thông tin tôi đưa"). Token i chấm điểm mọi token j bằng qᵢ·kⱼ, biến điểm thành xác suất bằng softmax (tuần 4), rồi lấy tổ hợp tuyến tính các value theo xác suất đó.

**Ví dụ tính tay.** T = 2 token, d = 2. Q = \[\[1, 0\], \[0, 1\]\], K = \[\[1, 0\], \[1, 1\]\], V = \[\[1, 2\], \[3, 4\]\] (mỗi hàng là một token).

1. QKᵀ: q₁·k₁ = 1, q₁·k₂ = 1, q₂·k₁ = 0, q₂·k₂ = 1. Ra \[\[1, 1\], \[0, 1\]\].
2. Chia √d = √2 ≈ 1,414: \[\[0,707; 0,707\], \[0; 0,707\]\].
3. Softmax từng hàng. Hàng 1 hai số bằng nhau → (0,5; 0,5). Hàng 2: e⁰ = 1, e⁰˙⁷⁰⁷ ≈ 2,028; tổng 3,028 → (0,330; 0,670).
4. Nhân V. Token 1: 0,5·(1, 2) + 0,5·(3, 4) = (2, 3). Token 2: 0,330·(1, 2) + 0,670·(3, 4) ≈ (2,34; 3,34).

```python
import numpy as np

def softmax(z, axis=-1):
    z = z - z.max(axis=axis, keepdims=True)   # trừ max cho ổn định số
    e = np.exp(z)
    return e / e.sum(axis=axis, keepdims=True)

Q = np.array([[1.0, 0.0], [0.0, 1.0]])   # (T=2, d=2)
K = np.array([[1.0, 0.0], [1.0, 1.0]])
V = np.array([[1.0, 2.0], [3.0, 4.0]])

S = Q @ K.T / np.sqrt(2)                  # (2,2)
A = softmax(S)                            # mỗi hàng cộng lại = 1
O = A @ V                                 # (2,2) @ (2,2) -> (2,2)
print("điểm S =\n", np.round(S, 3))
print("trọng số A =\n", np.round(A, 3))
print("đầu ra O =\n", np.round(O, 3))
```

Kết quả kỳ vọng:

```bash
điểm S =
 [[0.707 0.707]
 [0.    0.707]]
trọng số A =
 [[0.5  0.5 ]
 [0.33 0.67]]
đầu ra O =
 [[2.   3.  ]
 [2.34 3.34]]
```

**Công thức** (Vaswani et al., 2017):

```latex
\mathrm{Attention}(Q, K, V) = \mathrm{softmax}\!\left( \frac{Q K^{\top}}{\sqrt{d}} \right) V
```

**Chuỗi shape đầy đủ của multi-head attention.** Các ký hiệu: B batch, T token, C kích thước model, h số head, d = C / h.

| Bước | Phép toán | Shape sau bước |
| --- | --- | --- |
| 0 | Đầu vào x | (B, T, C) |
| 1 | q = x @ W\_qᵀ (tương tự k, v) | (B, T, C) |
| 2 | Tách head: reshape | (B, T, h, d) |
| 3 | Đưa head lên trước: transpose(1, 2) | (B, h, T, d) |
| 4 | Điểm: q @ k.transpose(-2, -1) / √d | (B, h, T, d) @ (B, h, d, T) → (B, h, T, T) |
| 5 | Causal mask (che tương lai), softmax theo chiều cuối | (B, h, T, T) |
| 6 | Trộn value: attn @ v | (B, h, T, T) @ (B, h, T, d) → (B, h, T, d) |
| 7 | Ghép head: transpose(1, 2) rồi reshape | (B, T, h, d) → (B, T, C) |
| 8 | Chiếu ra: y = out @ W\_oᵀ | (B, T, C) |

```mermaid
flowchart TD
    x["x (B,T,C)"] --> qkv["q, k, v (B,T,C)"]
    qkv --> split["tách head (B,h,T,d)"]
    split --> sc["q @ kᵀ / √d (B,h,T,T)"]
    sc --> sm["mask + softmax (B,h,T,T)"]
    sm --> av["attn @ v (B,h,T,d)"]
    split --> av
    av --> merge["ghép head (B,T,C)"]
    merge --> y["y = out @ W_oᵀ (B,T,C)"]
```

**Code.**

```python
import numpy as np
rng = np.random.default_rng(0)

def softmax(z, axis=-1):
    z = z - z.max(axis=axis, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=axis, keepdims=True)

B, T, C, h = 2, 5, 16, 4        # batch, độ dài chuỗi, kích thước model, số head
d = C // h                       # kích thước mỗi head = 4

x  = rng.standard_normal((B, T, C))
Wq, Wk, Wv, Wo = (rng.standard_normal((C, C)) * 0.1 for _ in range(4))  # kiểu (out, in)

q = x @ Wq.T; k = x @ Wk.T; v = x @ Wv.T                 # (B,T,C)
print("q            ", q.shape)
q = q.reshape(B, T, h, d).transpose(0, 2, 1, 3)         # (B,h,T,d)
k = k.reshape(B, T, h, d).transpose(0, 2, 1, 3)
v = v.reshape(B, T, h, d).transpose(0, 2, 1, 3)
print("q tách head  ", q.shape)

scores = q @ k.transpose(0, 1, 3, 2) / np.sqrt(d)      # (B,h,T,d)@(B,h,d,T)
print("scores       ", scores.shape)
mask = np.triu(np.ones((T, T), dtype=bool), k=1)        # True ở phía trên đường chéo = tương lai
scores = np.where(mask, -np.inf, scores)                # broadcast (T,T) lên (B,h,T,T)
attn = softmax(scores)                                  # (B,h,T,T)
out = attn @ v                                          # (B,h,T,T)@(B,h,T,d)
print("attn @ v     ", out.shape)
out = out.transpose(0, 2, 1, 3).reshape(B, T, C)        # ghép head lại
y = out @ Wo.T                                          # (B,T,C)
print("đầu ra       ", y.shape)
print("hàng 0 của attn (head 0):", np.round(attn[0, 0, 0], 3))
print("tổng mỗi hàng attn = 1?", np.allclose(attn.sum(-1), 1))
```

Kết quả kỳ vọng:

```bash
q             (2, 5, 16)
q tách head   (2, 4, 5, 4)
scores        (2, 4, 5, 5)
attn @ v      (2, 4, 5, 4)
đầu ra        (2, 5, 16)
hàng 0 của attn (head 0): [1. 0. 0. 0. 0.]
tổng mỗi hàng attn = 1? True
```

Hàng 0 là \[1, 0, 0, 0, 0\] vì token đầu tiên chỉ được nhìn chính nó: mask đã đặt −∞ cho mọi token tương lai, và e^(−∞) = 0. Shape đầu ra bằng shape đầu vào: nhờ vậy có thể xếp chồng hàng chục lớp attention và cộng vào residual stream.

**Liên hệ LLM.** Ma trận điểm (B, h, T, T) tăng theo **bình phương** độ dài ngữ cảnh. Với T = 8.192 và h = 32 head, ở FP16 (2 byte/số), một câu, một lớp cần 8.192² × 32 × 2 ≈ 4,3 GB, hơn nửa VRAM của RTX 5060. Đó là lý do FlashAttention tính attention theo từng khối mà không lưu cả ma trận này. Khi sinh token, model lưu lại k, v của các token cũ (KV cache, shape (B, h, T, d) cho mỗi lớp) để không phải tính lại. Nhiều model mở như Llama 3 dùng GQA: số head của k, v ít hơn của q, và broadcasting ở chiều head giúp ghép chúng lại. Bạn sẽ gặp lại tất cả ở chặng 2 và 3.

### 7. SVD và low-rank: trực giác ngắn

**Vì sao cần.** Tuần 13 bạn sẽ fine-tune LLM bằng LoRA trên RTX 5060 8 GB. LoRA dựa trên một ý: thay đổi cần thiết cho một ma trận lớn thường có "hạng thấp", tức mô tả được bằng rất ít số.

**Trực giác.** SVD (phân tích giá trị kỳ dị) nói rằng mọi ma trận đều là: quay → co giãn theo các trục → quay. Các hệ số co giãn gọi là *giá trị kỳ dị*, xếp giảm dần. Nếu chỉ vài giá trị đầu lớn, còn lại gần 0, ta giữ vài thành phần đầu là đủ xấp xỉ ma trận. Giống nén ảnh: giữ các "nét chính", bỏ chi tiết vụn.

**Ví dụ tính tay.** Ma trận hạng 1 = một cột nhân một hàng. Lấy u = (1, 2) (cột) và v = (3, 1, 2) (hàng):

- u vᵀ = \[\[1·3, 1·1, 1·2\], \[2·3, 2·1, 2·2\]\] = \[\[3, 1, 2\], \[6, 2, 4\]\].
- Hàng 2 đúng bằng 2 lần hàng 1: ma trận chỉ có "một hướng thông tin".
- Lưu 6 số bằng 2 + 3 = 5 số. Với ma trận lớn, khoản tiết kiệm rất lớn: W 4.096×4.096 có 16.777.216 số; hai ma trận hạng 8 (4.096×8 và 8×4.096) chỉ có 65.536 số, khoảng 0,39%.

**Công thức.**

```latex
W = U \Sigma V^{\top} \approx \sum_{i=1}^{r} \sigma_i \mathbf{u}_i \mathbf{v}_i^{\top}, \qquad \text{LoRA: } W' = W + B A,\ B \in \mathbb{R}^{d \times r},\ A \in \mathbb{R}^{r \times k}
```

**Code.**

```python
import numpy as np
rng = np.random.default_rng(0)

# Tạo ma trận 100x100 "thật ra" chỉ có hạng 2, cộng thêm chút nhiễu
U = rng.standard_normal((100, 2))
V = rng.standard_normal((2, 100))
M = U @ V + 0.01 * rng.standard_normal((100, 100))

s = np.linalg.svd(M, compute_uv=False)     # các giá trị kỳ dị, giảm dần
print("5 giá trị kỳ dị lớn nhất:", np.round(s[:5], 2))

# Xấp xỉ hạng r: giữ r thành phần lớn nhất
Uf, sf, Vt = np.linalg.svd(M)
for r in [1, 2, 10]:
    Mr = Uf[:, :r] * sf[:r] @ Vt[:r]
    err = np.linalg.norm(M - Mr) / np.linalg.norm(M)
    print(f"r={r:2d}: tham số = {100*r + r*100:5d} (so với 10000), sai số tương đối = {err:.4f}")
```

Kết quả kỳ vọng:

```bash
5 giá trị kỳ dị lớn nhất: [111.65  85.25   0.19   0.19   0.18]
r= 1: tham số =   200 (so với 10000), sai số tương đối = 0.6069
r= 2: tham số =   400 (so với 10000), sai số tương đối = 0.0070
r=10: tham số =  2000 (so với 10000), sai số tương đối = 0.0060
```

Hai giá trị kỳ dị đầu vượt trội, phần còn lại chỉ là nhiễu. Với r = 2, sai số còn 0,7% dù chỉ dùng 4% số tham số. Tăng lên r = 10 gần như không cải thiện.

**Liên hệ LLM.** LoRA (Hu et al., 2021) đóng băng W gốc và chỉ học phần cộng thêm BA có hạng r nhỏ (thường 8–64). Vì vậy fine-tune model 7–8B trên 8 GB VRAM mới khả thi (kèm lượng tử hoá, tuần 13). GQA, MLA và nhiều kỹ thuật nén KV cache cũng dựa trên trực giác low-rank tương tự.

### 8. Vector riêng (tuỳ chọn, buổi 4)

**Vì sao cần.** Mục này không bắt buộc. Nó đi kèm chương 14 của 3Blue1Brown trong lịch buổi 4. Vector riêng (eigenvector) giải thích điều gì xảy ra khi nhân **cùng một** ma trận nhiều lần, và là nền của PCA (giảm chiều dữ liệu).

**Trực giác.** Khi một ma trận biến đổi mặt phẳng, hầu hết vector bị đổi hướng. Nhưng có thể có vài hướng đặc biệt chỉ bị kéo dài hoặc co lại, vẫn nằm trên đường thẳng cũ của nó. Hình dung một tấm cao su bị kéo theo một hướng: sợi chỉ nằm dọc hướng kéo chỉ dài ra, không xoay. Hướng đó là vector riêng; hệ số kéo dài là giá trị riêng (eigenvalue) λ.

**Ví dụ tính tay.**

- Co giãn S = \[\[2, 0\], \[0, 0,5\]\]: S·(1, 0) = (2, 0) = 2·(1, 0), nên (1, 0) là vector riêng với λ = 2. Tương tự (0, 1) với λ = 0,5.
- Trượt H = \[\[1, 1\], \[0, 1\]\]: H·(1, 0) = (1, 0), nên (1, 0) là vector riêng với λ = 1. Hướng khác bị nghiêng: (0, 1) thành (1, 1).
- A = \[\[2, 1\], \[1, 2\]\]: A·(1, 1) = (3, 3) = 3·(1, 1), λ = 3. A·(1, −1) = (1, −1), λ = 1.
- Quay 90°: mọi vector khác 0 đều đổi hướng, nên không có vector riêng số thực. NumPy trả về số phức ±i; đó không phải lỗi.

**Công thức.**

```latex
A \mathbf{v} = \lambda \mathbf{v}, \qquad \mathbf{v} \neq \mathbf{0}
```

**Code.**

```python
import numpy as np

A = np.array([[2.0, 1.0],
              [1.0, 2.0]])               # ma trận đối xứng
lam, vecs = np.linalg.eigh(A)            # eigh dành cho ma trận đối xứng
print("lambda:", lam)
print("vector riêng (theo cột):\n", vecs.round(4))
for k in range(2):
    v = vecs[:, k]
    print(f"A @ v{k} =", (A @ v).round(4), "| lambda * v =", (lam[k] * v).round(4))

# Nhân A nhiều lần vào một vector bất kỳ: hướng hội tụ về vector riêng có |lambda| lớn nhất
x = np.array([1.0, 0.0])
for _ in range(10):
    x = A @ x
    x = x / np.linalg.norm(x)
print("sau 10 lần nhân:", x.round(4))

R = np.array([[0.0, -1.0], [1.0, 0.0]])  # quay 90 độ
print("lambda của phép quay:", np.linalg.eigvals(R))
```

Kết quả khi chạy trên sandbox:

```bash
lambda: [1. 3.]
vector riêng (theo cột):
 [[-0.7071  0.7071]
 [ 0.7071  0.7071]]
A @ v0 = [-0.7071  0.7071] | lambda * v = [-0.7071  0.7071]
A @ v1 = [2.1213 2.1213] | lambda * v = [2.1213 2.1213]
sau 10 lần nhân: [0.7071 0.7071]
lambda của phép quay: [0.+1.j 0.-1.j]
```

Vector riêng được chuẩn hoá về độ dài 1, nên (1, 1) hiện ra thành (0,7071; 0,7071); dấu có thể ngược tuỳ máy. Bắt đầu từ (1, 0) và nhân A mười lần, vector quay dần về hướng (1, 1) của λ = 3, vì thành phần theo hướng đó được nhân 3 mỗi lần, còn thành phần kia chỉ nhân 1.

**Liên hệ LLM.** Một mạng sâu nhân tín hiệu (và gradient) qua rất nhiều ma trận. Nếu các ma trận đó có hệ số kéo dài lớn hơn 1 theo một hướng, giá trị nổ to sau vài chục lớp; nhỏ hơn 1 thì teo về 0. Đây là lý do cách khởi tạo trọng số và các lớp chuẩn hoá (sẽ gặp ở các tuần sau) cố giữ độ lớn ổn định. Trên video, chỉ cần đoạn đầu chương 14 (vector “ở lại trên span của nó”); phần dùng định thức để tìm λ có thể bỏ qua.

### Hiểu lầm thường gặp

- **"Tích vô hướng lớn nghĩa là rất giống nhau."** Chưa chắc. Vector dài cho tích vô hướng lớn dù góc không nhỏ. Muốn so hướng thuần tuý phải dùng cosine. Đó cũng là lý do attention chia cho √d.
- **"`x.T` luôn đảo hai chiều cuối."** Chỉ đúng với ma trận 2 chiều. Với tensor (B, h, T, d), dùng `transpose(-2, -1)`.
- **"`reshape(B, h, T, d)` trực tiếp từ (B, T, C) là được, shape đúng mà."** Shape đúng nhưng dữ liệu bị xáo trộn giữa token và head. Phải reshape thành (B, T, h, d) rồi mới transpose. Code chạy không lỗi, chỉ model học kém: đây là lỗi nguy hiểm nhất.
- **"Từng chiều của embedding thật có nghĩa như 'hoàng gia', 'nữ'."** Chỉ đúng với ví dụ đồ chơi. Trong model thật, nghĩa nằm ở **hướng** (tổ hợp nhiều chiều), không nằm ở từng toạ độ.

## Hướng dẫn lab từng bước

Lab tuần này có ba sản phẩm: ảnh lưới biến đổi (buổi 1), bảng so tốc độ matmul (buổi 2), và bộ kiểm tra shape bằng PyTorch (buổi 3). Mọi bước chạy trên **CPU**, trên PC hoặc MacBook Air M3 đều được. Phần có `# TODO` là phần bạn tự viết; phần còn lại là hạ tầng, chép nguyên.

### Cấu trúc thư mục

```bash
ai-roadmap/
├── week01/                 # đã có từ tuần 1
└── week02/
    ├── grid_transform.py   # bước 1
    ├── grid_transform.png  # ảnh do bước 1 sinh ra
    ├── matmul_loops.py     # bước 2
    ├── check_shapes.py     # bước 3
    └── README.md           # bước 4
```

### Bước 0 — Chuẩn bị môi trường (15 phút)

**Mục tiêu:** có `numpy`, `matplotlib`, `torch` trong môi trường ảo của repo.

Trên cả PC (Ubuntu/WSL2) và Mac, trong thư mục repo:

```bash
cd ~/ai-roadmap
mkdir -p week02 && cd week02
source ../.venv/bin/activate          # môi trường tạo bằng uv ở tuần 1
uv pip install numpy matplotlib torch
python -c "import numpy, matplotlib, torch; print(numpy.__version__, matplotlib.__version__, torch.__version__)"
```

Kết quả kỳ vọng: ba số phiên bản, với torch ≥ 2.11. Trên PC, wheel PyPI mặc định đã kèm CUDA 13.0 nên tải khá nặng (vài GB); tuần này chỉ dùng CPU nhưng cài luôn để các tuần sau khỏi cài lại. **Không** dùng wheel `cu126` hay PyTorch < 2.7: chúng không có kernel cho RTX 5060 (sm\_120). Nếu chưa có `.venv`, chạy `uv venv` ở thư mục gốc repo trước.

### Bước 1 — Vẽ lưới trước/sau biến đổi (buổi 1, \~90 phút)

**Mục tiêu:** thấy tận mắt "ma trận = phép biến đổi" và "cột của ma trận = nơi i, j đến".

Mẹo quan trọng: xếp các điểm thành một ma trận (2, N), mỗi **cột** là một điểm. Khi đó một phép `M @ P` biến đổi tất cả điểm cùng lúc, không cần vòng for.

Tạo `week02/grid_transform.py`:

```python
"""Vẽ lưới điểm trước/sau khi nhân với 3 ma trận 2x2."""
import numpy as np
import matplotlib
matplotlib.use("Agg")            # không cần màn hình; bỏ dòng này nếu muốn plt.show()
import matplotlib.pyplot as plt

def make_grid(lo=-2, hi=2, n=9):
    """Trả về mảng (2, N): mỗi CỘT là một điểm (x, y)."""
    xs = np.linspace(lo, hi, n)
    X, Y = np.meshgrid(xs, xs)
    return np.vstack([X.ravel(), Y.ravel()])      # (2, n*n)

theta = np.deg2rad(30)
MATS = {
    # TODO: điền 3 ma trận 2x2 bằng np.array([[., .], [., .]])
    "Quay 30°": None,            # gợi ý: dùng np.cos(theta), np.sin(theta)
    "Co giãn (2, 0.5)": None,    # x nhân 2, y nhân 0.5
    "Trượt k=1": None,           # i đứng yên, j đến (1, 1)
}

def plot_one(ax, M, title):
    P = make_grid()                 # (2, 81)
    Q = None                        # TODO: biến đổi MỌI điểm bằng một phép nhân ma trận
    ax.scatter(P[0], P[1], s=8, c="lightgray", label="trước")
    ax.scatter(Q[0], Q[1], s=8, c="tab:blue", label="sau")
    # Vẽ i-mũ, j-mũ sau biến đổi = 2 cột của M
    ax.quiver(0, 0, M[0, 0], M[1, 0], angles="xy", scale_units="xy", scale=1, color="tab:green")
    ax.quiver(0, 0, M[0, 1], M[1, 1], angles="xy", scale_units="xy", scale=1, color="tab:red")
    ax.set_title(title); ax.set_aspect("equal"); ax.grid(alpha=0.3)
    ax.set_xlim(-4.5, 4.5); ax.set_ylim(-4.5, 4.5)

if __name__ == "__main__":
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.5))
    for ax, (name, M) in zip(axes, MATS.items()):
        plot_one(ax, M, name)
        print(f"{name:18s} det = {np.linalg.det(M):.3f}")
    axes[0].legend(loc="upper left")
    fig.tight_layout()
    fig.savefig("grid_transform.png", dpi=120)
    print("Đã lưu grid_transform.png")
```

Chạy:

```bash
python grid_transform.py
```

**Kết quả kỳ vọng:**

```bash
Quay 30°           det = 1.000
Co giãn (2, 0.5)   det = 1.000
Trượt k=1          det = 1.000
Đã lưu grid_transform.png
```

Ảnh có ba ô. Ô "Quay": lưới xanh là lưới xám xoay ngược chiều kim đồng hồ 30°, mũi tên xanh lá ở khoảng (0,87; 0,5). Ô "Co giãn": lưới trải từ x = −4 đến 4 nhưng chỉ cao từ y = −1 đến 1. Ô "Trượt": hàng y = 2 lệch sang phải 2 đơn vị, hàng y = 0 đứng yên, mũi tên đỏ chỉ (1, 1). Cả ba det = 1 vì chúng đều giữ nguyên diện tích (Bài giảng 1 mục 3).

**Tự kiểm tra đúng/sai:**

- Thêm vào cuối file: `for M in MATS.values(): assert np.allclose(M @ [1, 0], M[:, 0]) and np.allclose(M @ [0, 1], M[:, 1])`. Chạy không lỗi là đúng quy ước cột.
- Điểm gốc (0, 0) phải nằm nguyên chỗ trong cả ba ô.
- Nếu ô quay xoay **theo** chiều kim đồng hồ, bạn đã đặt sai dấu của sin.

**Mở rộng (tuỳ chọn, 20 phút):** thêm ô thứ tư với M = \[\[1, 2\], \[2, 4\]\] (đổi `subplots(1, 4)`). Mọi điểm sẽ nằm trên một đường thẳng và det = 0: hai cột cùng phương nên span chỉ là một đường. Đây là ma trận hạng 1, liên hệ với mục low-rank của Bài giảng 2. Thử thêm ma trận ghép `H @ R` và `R @ H` để thấy thứ tự quan trọng.

**Nếu bị kẹt:**

- *Gợi ý nhẹ:* viết ra giấy nơi (1, 0) và (0, 1) đi đến, rồi đặt chúng làm **cột**. Quay 30°: (1, 0) đến (cos 30°, sin 30°).
- *Gợi ý vừa:* lỗi `TypeError: 'NoneType' object is not subscriptable` nghĩa là bạn chưa điền `Q` hoặc một ma trận. Lỗi `matmul: Input operand 1 has a mismatch` nghĩa là bạn viết `P @ M` thay vì `M @ P`.
- *Gợi ý mạnh:* `"Quay 30°": np.array([[np.cos(theta), -np.sin(theta)], [np.sin(theta), np.cos(theta)]])`, `"Co giãn (2, 0.5)": np.array([[2.0, 0.0], [0.0, 0.5]])`, `"Trượt k=1": np.array([[1.0, 1.0], [0.0, 1.0]])`, và `Q = M @ P`.

### Bước 2 — Matmul bằng 3 vòng for so với `@` (buổi 2, \~90 phút)

**Mục tiêu:** tự cài đặt công thức C\[i\]\[j\] = Σₖ A\[i\]\[k\]·B\[k\]\[j\]; chứng minh bằng số đo rằng thư viện tối ưu nhanh hơn hàng trăm lần.

Tạo `week02/matmul_loops.py`:

```python
"""Nhân ma trận bằng 3 vòng for, so với toán tử @."""
import time
import numpy as np

def matmul_loops(A, B):
    """A, B là list lồng nhau (list of list). Trả về C = A @ B dạng list."""
    m, n = len(A), len(A[0])
    n2, p = len(B), len(B[0])
    assert n == n2, f"Không nhân được: ({m}x{n}) @ ({n2}x{p})"
    C = [[0.0] * p for _ in range(m)]
    # TODO: 3 vòng for lồng nhau theo i (hàng A), j (cột B), k (chiều chung)
    #       C[i][j] = tích vô hướng hàng i của A và cột j của B
    return C

if __name__ == "__main__":
    # Kiểm tra nhanh với ví dụ tính tay ở Bài giảng 1
    print("2x2:", matmul_loops([[1, 2], [3, 4]], [[5, 6], [7, 8]]))

    rng = np.random.default_rng(42)
    N = 300
    A = rng.standard_normal((N, N))
    B = rng.standard_normal((N, N))

    t0 = time.perf_counter()
    C_loop = matmul_loops(A.tolist(), B.tolist())   # list Python thuần
    t_loop = time.perf_counter() - t0

    t0 = time.perf_counter()
    for _ in range(100):
        C_np = A @ B
    t_np = (time.perf_counter() - t0) / 100

    err = np.max(np.abs(np.array(C_loop) - C_np))
    print(f"3 vòng for : {t_loop:8.3f} s")
    print(f"A @ B      : {t_np*1e3:8.3f} ms")
    print(f"Nhanh hơn  : ~{t_loop / t_np:,.0f} lần")
    print(f"Sai lệch lớn nhất: {err:.2e}")
    print(f"Số phép nhân: {N**3:,}")
```

Chạy:

```bash
python matmul_loops.py
```

**Kết quả kỳ vọng.** Khi thử trên một máy chủ 2 nhân với Python 3.13, ta được:

```bash
2x2: [[19.0, 22.0], [43.0, 50.0]]
3 vòng for :    2.238 s
A @ B      :    8.714 ms
Nhanh hơn  : ~257 lần
Sai lệch lớn nhất: 5.68e-14
Số phép nhân: 27,000,000
```

Máy chủ đó có `@` chậm bất thường vì chỉ có 2 nhân và bị chia sẻ. Khoảng hợp lý trên máy của bạn (**ước tính**):

| Đại lượng | Ryzen 5 4600G / M3 (ước tính) | Ghi chú |
| --- | --- | --- |
| 3 vòng for | 1,5–5 s | 27 triệu lượt nhân–cộng, mỗi lượt vài chục ns trong trình thông dịch Python |
| `A @ B` | 0,2–3 ms | 54 MFLOP; BLAS dùng SIMD + nhiều lõi + tối ưu cache |
| Tỉ lệ | vài trăm đến vài nghìn lần | Con số cụ thể không quan trọng, bậc độ lớn mới quan trọng |
| Sai lệch | 1e-14 đến 1e-12 | Khác thứ tự cộng dấu phẩy động, không phải lỗi |

**Tự kiểm tra đúng/sai:**

- Dòng `2x2` phải ra đúng `[[19.0, 22.0], [43.0, 50.0]]`.
- Sai lệch lớn nhất phải < 1e-9. Nếu cỡ 1 trở lên, bạn đã đảo chỉ số (ví dụ `B[j][k]` thay vì `B[k][j]`).
- Thử đổi `N` thành 150: thời gian vòng for phải giảm khoảng 8 lần (trên máy thử: 0,20 s so với 2,17 s, tức \~11 lần do thêm hiệu ứng cache). Đó là bằng chứng thực nghiệm cho chi phí N³.
- Thử nhân hai ma trận không khớp shape, ví dụ `matmul_loops([[1, 2, 3]], [[1, 2, 3]])`: phải báo `AssertionError: Không nhân được: (1x3) @ (1x3)`.

**Mở rộng (tuỳ chọn):** viết bản thứ hai thay vòng `k` trong cùng bằng `np.dot(A[i, :], B[:, j])` trên mảng NumPy. Đo thời gian: nó nằm giữa hai bản trên. Bài học: càng đẩy nhiều vòng lặp xuống thư viện biên dịch càng nhanh. Tuần CUDA bạn sẽ viết chính vòng lặp này thành kernel GPU.

**Nếu bị kẹt:**

- *Gợi ý nhẹ:* vòng ngoài chạy `i in range(m)`, vòng giữa `j in range(p)`, vòng trong `k in range(n)`.
- *Gợi ý vừa:* trong vòng `j`, khởi tạo `s = 0.0`; vòng `k` cộng dồn `s += A[i][k] * B[k][j]`; sau vòng `k` gán `C[i][j] = s`.
- *Gợi ý mạnh (lời giải):*

```python
    for i in range(m):
        for j in range(p):
            s = 0.0
            for k in range(n):
                s += A[i][k] * B[k][j]
            C[i][j] = s
```

- Nếu vòng for chạy quá 1 phút: kiểm tra bạn có truyền `A.tolist()` không. Lặp trên mảng NumPy từng phần tử (`A[i, k]`) còn chậm hơn list vì mỗi lần truy cập phải tạo đối tượng số Python mới.

### Bước 3 — Bài tập shape, kiểm bằng PyTorch (buổi 3, \~120 phút)

**Mục tiêu:** dự đoán shape **trước** khi chạy, rồi để PyTorch chấm. Tự viết hàm attention và so với hàm chuẩn `F.scaled_dot_product_attention`.

Quy tắc làm bài: điền **tất cả** dự đoán trên giấy hoặc trong file rồi mới chạy lần đầu. Ghi lại số câu đúng lần đầu vào README; đó là thước đo thật của bạn.

Tạo `week02/check_shapes.py`:

```python
"""Dự đoán shape trước, rồi để PyTorch kiểm tra."""
import math
import torch
import torch.nn as nn
import torch.nn.functional as F

torch.manual_seed(0)
B, T, C, H = 2, 5, 8, 3        # chọn các số KHÁC nhau để lộ lỗi nhầm chiều

def check(name, tensor, predicted):
    actual = tuple(tensor.shape)
    status = "OK " if actual == predicted else "SAI"
    print(f"[{status}] {name:28s} dự đoán {str(predicted):16s} thực tế {actual}")
    return actual == predicted

# ---------- Phần 1: X @ W và nn.Linear ----------
X = torch.randn(B, T, C)
W = torch.randn(C, H)
lin = nn.Linear(C, H)

PRED = {
    "X @ W":        None,    # TODO: tự điền tuple, ví dụ (1, 2, 3)
    "lin.weight":   None,    # TODO
    "lin(X)":       None,    # TODO
}
ok = True
ok &= check("X @ W", X @ W, PRED["X @ W"])
ok &= check("lin.weight", lin.weight, PRED["lin.weight"])
ok &= check("lin(X)", lin(X), PRED["lin(X)"])

# ---------- Phần 2: attention một head ----------
d = 4
Q, K, V = (torch.randn(B, T, d) for _ in range(3))

def attention(q, k, v, causal=False):
    """q, k, v: (..., T, d) -> trả về (đầu ra (..., T, d), điểm (..., T, T))"""
    d_k = q.shape[-1]
    scores = None   # TODO: q nhân k chuyển vị (hai chiều cuối), chia sqrt(d_k)
    if causal:
        Tq = q.shape[-2]
        mask = torch.triu(torch.ones(Tq, Tq, dtype=torch.bool), diagonal=1)
        scores = scores.masked_fill(mask, float("-inf"))   # che token tương lai
    w = None        # TODO: softmax theo chiều cuối
    return w @ v, scores

out, scores = attention(Q, K, V)
ok &= check("Q @ K^T", scores, None)               # TODO: dự đoán
ok &= check("attention(Q,K,V)", out, None)         # TODO: dự đoán
ref = F.scaled_dot_product_attention(Q, K, V)
print("  khớp F.scaled_dot_product_attention:", torch.allclose(out, ref, atol=1e-5))
out_c, _ = attention(Q, K, V, causal=True)
ref_c = F.scaled_dot_product_attention(Q, K, V, is_causal=True)
print("  khớp bản causal:", torch.allclose(out_c, ref_c, atol=1e-5))

# ---------- Phần 3: multi-head ----------
nh = 2                     # số head
dh = C // nh               # 4
q = nn.Linear(C, C, bias=False)(X)                            # (B,T,C)
qh = q.view(B, T, nh, dh).transpose(1, 2)
ok &= check("q tách head", qh, None)                          # TODO
s = qh @ qh.transpose(-2, -1)
ok &= check("điểm multi-head", s, None)                       # TODO
merged = (s.softmax(-1) @ qh).transpose(1, 2).reshape(B, T, C)
ok &= check("ghép head", merged, None)                        # TODO

# ---------- Phần 4: broadcasting ----------
CASES = [
    ((2, 4, 5, 4), (4, 5),     None),   # TODO: cột 3 là dự đoán (tuple hoặc "lỗi")
    ((3, 1, 5, 4), (2, 4, 6),  None),
    ((4, 1, 5, 8), (3, 8, 2),  None),
    ((2, 5, 8),    (5, 8),     None),
]
for a, b, pred in CASES:
    try:
        r = torch.randn(*a) @ torch.randn(*b)
        ok &= check(f"{a} @ {b}", r, pred)
    except RuntimeError as e:
        status = "OK " if pred == "lỗi" else "SAI"
        ok &= (pred == "lỗi")
        print(f"[{status}] {str(a)} @ {str(b)} -> RuntimeError: {str(e)[:60]}")

print("\nTẤT CẢ ĐÚNG" if ok else "\nCÒN CHỖ SAI — đọc lại Bài giảng 2 mục 5")
```

Chạy:

```bash
python check_shapes.py
```

**Kết quả kỳ vọng** khi mọi dự đoán và hàm `attention` đều đúng:

```bash
[OK ] X @ W                        dự đoán (2, 5, 3)        thực tế (2, 5, 3)
[OK ] lin.weight                   dự đoán (3, 8)           thực tế (3, 8)
[OK ] lin(X)                       dự đoán (2, 5, 3)        thực tế (2, 5, 3)
[OK ] Q @ K^T                      dự đoán (2, 5, 5)        thực tế (2, 5, 5)
[OK ] attention(Q,K,V)             dự đoán (2, 5, 4)        thực tế (2, 5, 4)
  khớp F.scaled_dot_product_attention: True
  khớp bản causal: True
[OK ] q tách head                  dự đoán (2, 2, 5, 4)     thực tế (2, 2, 5, 4)
[OK ] điểm multi-head              dự đoán (2, 2, 5, 5)     thực tế (2, 2, 5, 5)
[OK ] ghép head                    dự đoán (2, 5, 8)        thực tế (2, 5, 8)
[OK ] (2, 4, 5, 4) @ (4, 5)        dự đoán (2, 4, 5, 5)     thực tế (2, 4, 5, 5)
[OK ] (3, 1, 5, 4) @ (2, 4, 6)     dự đoán (3, 2, 5, 6)     thực tế (3, 2, 5, 6)
[OK ] (4, 1, 5, 8) @ (3, 8, 2)     dự đoán (4, 3, 5, 2)     thực tế (4, 3, 5, 2)
[OK ] (2, 5, 8) @ (5, 8) -> RuntimeError: mat1 and mat2 shapes cannot be multiplied (10x8 and 5x8)

TẤT CẢ ĐÚNG
```

Các shape trên đã được kiểm bằng NumPy (cùng luật broadcasting với PyTorch). Dòng lỗi cuối có thể khác chút ít về câu chữ giữa các phiên bản PyTorch; quan trọng là nó là `RuntimeError`.

**Tự kiểm tra đúng/sai:**

- Hai dòng "khớp" phải là `True`. Nếu shape đúng mà giá trị `False`, kiểm tra: có chia `sqrt(d_k)` không; softmax có theo `dim=-1` không.
- Đếm số `[OK ]` ở lần chạy đầu tiên, trước khi sửa. Mục tiêu: ≥ 10/12.
- Thêm thử thách: đổi `transpose(1, 2)` trong phần 3 thành reshape thẳng `q.view(B, nh, T, dh)`. Shape vẫn đúng (2, 2, 5, 4) nhưng dữ liệu sai. Hãy chứng minh bằng `torch.equal(...)` so với bản đúng: kết quả phải là `False`.

**Nếu bị kẹt:**

- *Gợi ý nhẹ:* áp checklist ở Bài giảng 2 mục 5: gạch chiều trong, giữ chiều ngoài, broadcast phần lô. `nn.Linear(in, out).weight` có shape (out, in).
- *Gợi ý vừa:* `Q @ K^T` là (B, T, d) @ (B, d, T). Với trường hợp (3, 1, 5, 4) @ (2, 4, 6): ma trận là (5, 4) @ (4, 6); chiều lô là (3, 1) với (2).
- *Gợi ý mạnh:* trong `attention`: `scores = q @ k.transpose(-2, -1) / math.sqrt(d_k)` và `w = torch.softmax(scores, dim=-1)`. Các dự đoán đúng chính là cột "thực tế" trong kết quả kỳ vọng ở trên. Nếu bạn phải xem đáp án, hãy làm lại Bài tập 5–7 ở phần sau vào hôm sau.
- Lỗi `ImportError` hoặc `ModuleNotFoundError: torch`: bạn chưa kích hoạt `.venv`; chạy lại bước 0.

### Bước 4 — README và commit (buổi 4, \~30 phút)

**Mục tiêu:** đóng gói tuần học thành bằng chứng kiểm chứng được.

Nội dung `week02/README.md` cần có:

1. **Máy và môi trường:** PC hay Mac; phiên bản Python, NumPy, PyTorch.
2. **Ảnh lưới:** nhúng `![lưới](grid_transform.png)` và 1–2 câu mô tả mỗi ô bằng lời của bạn ("ô trượt: j đi đến (1, 1) nên…").
3. **Bảng số đo matmul:** thời gian vòng for, thời gian `@`, tỉ lệ, sai lệch; thêm một dòng với N = 150 để thấy tỉ lệ \~8.
4. **Kết quả bài shape:** số câu đúng ở lần chạy đầu (x/12), câu nào sai và vì sao.
5. **Ba câu "Cuối tuần trả lời được"**, mỗi câu 2–4 câu trả lời bằng lời của bạn.

Commit:

```bash
cd ~/ai-roadmap
git add week02/
git commit -m "week02: linear algebra — grid transforms, matmul loops, shape checks"
git log --oneline -3
```

**Kết quả kỳ vọng:** `git log` hiện commit mới ở đầu; `git status` báo "nothing to commit, working tree clean".

### Tiêu chí đạt

| Tiêu chí | Ngưỡng đạt |
| --- | --- |
| `grid_transform.png` | 3 ô đúng hình; assert quy ước cột chạy không lỗi |
| `matmul_loops.py` | Ví dụ 2×2 đúng; sai lệch so với `@` < 1e-9 trên 300×300 |
| Bảng số đo | Có số thật của máy bạn, có dòng N = 150 |
| `check_shapes.py` | In "TẤT CẢ ĐÚNG"; hai dòng "khớp" là `True`; lần đầu ≥ 10/12 |
| README | Đủ 5 mục; câu trả lời viết bằng lời của bạn |
| Git | `week02/` đã commit |

## Bài tập có lời giải

Mười hai bài, từ dễ đến khó. Làm trên giấy trước, rồi kiểm tra bằng NumPy trong `week02/exercises.py`. Chỉ mở Lời giải sau khi đã có đáp số của riêng bạn. Mọi con số dưới đây đã chạy thử bằng Python 3.13 và NumPy trên CPU; các bài chỉ dùng NumPy nên chạy được trên cả Mac và PC.

### Bài 1 (Dễ) — Phép toán trên vector

**Đề.** Cho v = (2, −1, 3) và w = (1, 4, 0). Tính v + w, 3v, v · w và ‖v‖.

**Lời giải.**

1. Cộng từng phần tử: v + w = (2 + 1, −1 + 4, 3 + 0) = (3, 3, 3).
2. Nhân vô hướng nhân từng phần tử: 3v = (6, −3, 9).
3. Tích vô hướng: v · w = 2·1 + (−1)·4 + 3·0 = 2 − 4 + 0 = −2. Số âm nghĩa là hai vector lệch nhau hơn 90°.
4. Chuẩn L2: ‖v‖ = √(4 + 1 + 9) = √14 ≈ 3,7417.

```python
import numpy as np
v = np.array([2., -1, 3]); w = np.array([1., 4, 0])
print(v + w, 3 * v, v @ w, np.linalg.norm(v))
# [3. 3. 3.] [ 6. -3.  9.] -2.0 3.7416573867739413
```

### Bài 2 (Dễ) — Tổ hợp tuyến tính và span

**Đề.** (a) Viết (7, 4) dưới dạng a·(1, 1) + b·(2, 1). (b) Hai vector (1, 2) và (2, 4) span ra cả mặt phẳng hay không?

**Lời giải.**

1. So từng toạ độ: toạ độ x cho a + 2b = 7, toạ độ y cho a + b = 4.
2. Trừ hai phương trình: b = 3. Thay vào: a = 1. Kiểm tra: 1·(1, 1) + 3·(2, 1) = (7, 4).
3. (b) (2, 4) = 2·(1, 2), hai vector cùng phương. Mọi tổ hợp a·(1, 2) + b·(2, 4) = (a + 2b)·(1, 2) đều nằm trên một đường thẳng qua gốc. Span chỉ là đường thẳng đó, không phải cả mặt phẳng; ví dụ (1, 0) không tạo ra được.

NumPy giải câu (a) bằng cách đặt hai vector làm cột của ma trận: `np.linalg.solve(np.array([[1., 2], [1, 1]]), [7, 4])` cho `[1. 3.]`. Đây chính là cách nhìn “M·x là tổ hợp các cột của M”.

### Bài 3 (Dễ) — Đọc ma trận qua cột

**Đề.** M = \[\[0, −1\], \[1, 0\]\]. i và j đi đâu? Tính M·(3, 1) và M·M·(3, 1). M là phép biến đổi gì?

**Lời giải.**

1. Cột 1 của M là (0, 1): i = (1, 0) đi tới (0, 1). Cột 2 là (−1, 0): j = (0, 1) đi tới (−1, 0).
2. M·(3, 1) = 3·(0, 1) + 1·(−1, 0) = (−1, 3).
3. M·(−1, 3) = (−1)·(0, 1) + 3·(−1, 0) = (−3, −1).
4. i quay từ trục x sang trục y, j quay từ trục y sang hướng âm trục x: M là phép quay 90° ngược chiều kim đồng hồ. Áp hai lần là quay 180°, nên (3, 1) thành (−3, −1), đúng với bước 3.

### Bài 4 (Vừa) — Thứ tự nhân ma trận

**Đề.** A = \[\[1, 2\], \[3, 4\]\], P = \[\[0, 1\], \[1, 0\]\]. Tính AP và PA bằng tay. Giải thích kết quả bằng cách nhìn cột và cách nhìn hàng.

**Lời giải.**

1. AP, cách nhìn hàng–cột: C₁₁ = 1·0 + 2·1 = 2, C₁₂ = 1·1 + 2·0 = 1, C₂₁ = 3·0 + 4·1 = 4, C₂₂ = 3·1 + 4·0 = 3. Vậy AP = \[\[2, 1\], \[4, 3\]\].
2. PA: C₁₁ = 0·1 + 1·3 = 3, C₁₂ = 0·2 + 1·4 = 4, C₂₁ = 1·1 + 0·3 = 1, C₂₂ = 1·2 + 0·4 = 2. Vậy PA = \[\[3, 4\], \[1, 2\]\].
3. Cách nhìn cột: cột j của AP là A nhân cột j của P. Cột 1 của P là (0, 1), nên cột 1 của AP là cột 2 của A. Nhân P bên phải đổi chỗ hai **cột** của A.
4. Cách nhìn hàng: hàng i của PA là hàng i của P nhân A. Hàng 1 của P là (0, 1), nên hàng 1 của PA là hàng 2 của A. Nhân P bên trái đổi chỗ hai **hàng**.
5. AP ≠ PA: nhân ma trận nói chung không giao hoán.

### Bài 5 (Vừa) — Dự đoán shape

**Đề.** Không chạy code, cho biết shape của `X @ Y` hoặc báo lỗi: (a) (3, 4) @ (4, 2); (b) (2, 3) @ (2, 3); (c) (8, 10, 64) @ (64, 32); (d) (8, 1, 5, 6) @ (3, 6, 7); (e) (4,) @ (4,); (f) (4,) @ (4, 3); (g) (2, 5, 6) @ (3, 6, 7).

**Lời giải.** Hai chiều cuối nhân theo quy tắc (m, n)(n, p) → (m, p). Các chiều phía trước là batch, ghép theo quy tắc broadcasting. Vector 1 chiều được tạm thêm một chiều 1 rồi bỏ đi sau khi nhân.

| Câu | Hai chiều cuối | Chiều batch | Kết quả |
| --- | --- | --- | --- |
| a | (3, 4)(4, 2) | không có | (3, 2) |
| b | (2, 3)(2, 3): 3 ≠ 2 | không có | Lỗi |
| c | (10, 64)(64, 32) | (8) với không có → (8) | (8, 10, 32) |
| d | (5, 6)(6, 7) | (8, 1) với (3) → (8, 3) | (8, 3, 5, 7) |
| e | (1, 4)(4, 1), bỏ cả hai chiều thêm | không có | () — một số |
| f | (1, 4)(4, 3), bỏ chiều thêm | không có | (3,) |
| g | (5, 6)(6, 7) | (2) với (3): 2 ≠ 3, không có số 1 | Lỗi |

Câu c là một lớp Linear áp cho cả batch: 8 câu, mỗi câu 10 token, 64 chiều vào, 32 chiều ra. Câu g lỗi dù hai chiều cuối khớp, vì chiều batch không broadcast được. Kiểm tra bằng `(np.zeros(a) @ np.zeros(b)).shape` trong `try/except ValueError`.

### Bài 6 (Vừa) — Đếm tham số và FLOPs của một lớp Linear

**Đề.** Một lớp `nn.Linear(512, 2048)` (giống lớp đầu của MLP trong một Transformer nhỏ). (a) `weight` có shape gì? (b) Tổng bao nhiêu tham số? (c) Đầu vào shape (8, 128, 512) thì đầu ra shape gì, tốn bao nhiêu FLOPs?

**Lời giải.**

1. PyTorch lưu `weight` theo (out, in) = (2048, 512). Mỗi hàng là một nơ-ron đầu ra.
2. Tham số: 512 × 2048 = 1.048.576 trọng số, cộng 2048 bias, tổng 1.050.624.
3. Coi 8 × 128 = 1024 token là 1024 hàng. Phép nhân là (1024, 512)(512, 2048) → (1024, 2048), reshape về (8, 128, 2048).
4. FLOPs = 2 × m × n × p = 2 × 1024 × 512 × 2048 = 2.147.483.648, khoảng 2,1 GFLOP. Số 2 là vì mỗi lần cộng dồn gồm một phép nhân và một phép cộng. Bias chỉ thêm 1024 × 2048 phép cộng, không đáng kể.
5. Quy tắc nhanh: FLOPs ≈ 2 × (số token) × (số tham số). Kiểm tra: 2 × 1024 × 1.048.576 = 2.147.483.648.

```python
import numpy as np
rng = np.random.default_rng(0)
fin, fout = 512, 2048
W = rng.standard_normal((fout, fin)).astype(np.float32)  # quy ước (out, in)
b = np.zeros(fout, np.float32)
X = rng.standard_normal((8, 128, fin)).astype(np.float32)
Y = X @ W.T + b
print(Y.shape, fin * fout + fout, 2 * 8 * 128 * fin * fout)
# (8, 128, 2048) 1050624 2147483648
```

### Bài 7 (Vừa) — Cosine similarity và ba “từ” giả lập

**Đề.** Ba embedding giả lập: mèo = (1, 2, 2), chó = (2, 2, 1), ô tô = (2, −2, 1). Tính cosine của từng cặp. Sau đó nhân vector mèo với 10 và tính lại cos(mèo, chó). Nhận xét.

**Lời giải.**

1. Độ dài: ‖mèo‖ = √(1 + 4 + 4) = 3; ‖chó‖ = √(4 + 4 + 1) = 3; ‖ô tô‖ = √(4 + 4 + 1) = 3. Cả ba cùng dài 3, nên mẫu số luôn là 9.
2. mèo · chó = 2 + 4 + 2 = 8, cos = 8/9 ≈ 0,889.
3. mèo · ô tô = 2 − 4 + 2 = 0, cos = 0: vuông góc, “không liên quan”.
4. chó · ô tô = 4 − 4 + 1 = 1, cos = 1/9 ≈ 0,111.
5. 10·mèo = (10, 20, 20) có độ dài 30. Tích vô hướng với chó là 80, cos = 80/(30 × 3) = 8/9, không đổi.

Nhận xét: cosine chỉ đo hướng, bỏ qua độ dài. Tích vô hướng thì khác: mèo · chó tăng từ 8 lên 80 khi phóng mèo gấp 10. Code kiểm tra in ra `0.8888888888888888 0.0 0.1111111111111111 0.8888888888888888`.

### Bài 8 (Vừa) — Chuyển vị và bẫy `.T`

**Đề.** (a) A shape (2, 3), B shape (3, 4). (AB)ᵀ có shape gì? Viết nó qua Aᵀ và Bᵀ. (b) K shape (2, 5, 8) là key của 2 câu, 5 token, 8 chiều. `K.T` cho shape gì? Muốn có Kᵀ để tính Q Kᵀ thì viết thế nào?

**Lời giải.**

1. AB có shape (2, 4), nên (AB)ᵀ có shape (4, 2).
2. (AB)ᵀ = BᵀAᵀ, đảo thứ tự. Kiểm tra shape: Bᵀ là (4, 3), Aᵀ là (3, 2), tích là (4, 2). Viết AᵀBᵀ thì (3, 2)(4, 3) không nhân được.
3. Trong NumPy, `.T` đảo **mọi** trục: `K.T.shape` là (8, 5, 2). Batch bị đẩy xuống cuối, sai hoàn toàn.
4. Cần đổi chỗ riêng hai trục cuối: `K.transpose(0, 2, 1)` hoặc `np.swapaxes(K, -1, -2)`, đều cho (2, 8, 5). Trong PyTorch viết `K.transpose(-2, -1)` hoặc `K.mT`.

### Bài 9 (Khó) — Attention tính tay

**Đề.** Một câu 2 token, d = 2. Q = \[\[1, 0\], \[0, 1\]\], K = \[\[1, 0\], \[1, 1\]\], V = \[\[10, 0\], \[0, 10\]\] (mỗi hàng là một token). Tính softmax(Q Kᵀ / √d) V, làm tròn 4 chữ số.

**Lời giải.**

1. S = Q Kᵀ, phần tử (i, j) là qᵢ · kⱼ. q₁ = (1, 0): q₁·k₁ = 1, q₁·k₂ = 1. q₂ = (0, 1): q₂·k₁ = 0, q₂·k₂ = 1. Vậy S = \[\[1, 1\], \[0, 1\]\].
2. Chia √2 ≈ 1,4142: S/√2 = \[\[0,7071; 0,7071\], \[0; 0,7071\]\].
3. Softmax theo hàng. Hàng 1 hai số bằng nhau nên ra (0,5; 0,5). Hàng 2: e⁰ = 1, e^0,7071 ≈ 2,0281; tổng 3,0281; trọng số (0,3302; 0,6698).
4. Nhân V: token 1 = 0,5·(10, 0) + 0,5·(0, 10) = (5, 5). Token 2 = 0,3302·(10, 0) + 0,6698·(0, 10) = (3,302; 6,698).
5. Đọc kết quả: token 2 “chú ý” token 2 nhiều hơn vì q₂ gần hướng k₂ hơn. Mỗi hàng đầu ra là tổ hợp lồi (trọng số dương, tổng 1) của các hàng V.

```python
import numpy as np
Q = np.array([[1., 0], [0, 1]]); K = np.array([[1., 0], [1, 1]]); V = np.array([[10., 0], [0, 10]])
S = Q @ K.T / np.sqrt(2)
W = np.exp(S - S.max(axis=-1, keepdims=True)); W /= W.sum(axis=-1, keepdims=True)
print(W.round(4)); print((W @ V).round(4))
# [[0.5    0.5   ]
#  [0.3302 0.6698]]
# [[5.     5.    ]
#  [3.3024 6.6976]]
```

### Bài 10 (Khó) — Thứ tự nhân và LoRA

**Đề.** LoRA thêm vào trọng số W₀ (d × d) một lượng BA, với B là (d × r), A là (r × d). Cho d = 4096, r = 8. (a) Ma trận đầy đủ d × d có bao nhiêu số? B và A có bao nhiêu số? (b) Với một vector x (d chiều), so FLOPs của (BA)x và B(Ax).

**Lời giải.**

1. Ma trận đầy đủ: 4096² = 16.777.216 số.
2. B và A: 4096 × 8 + 8 × 4096 = 65.536 số, ít hơn 256 lần.
3. (BA)x: tính BA trước là (d × r)(r × d), tốn 2·d·r·d = 268.435.456 FLOPs; rồi nhân ma trận d × d với x tốn 2·d·d = 33.554.432. Tổng 301.989.888.
4. B(Ax): Ax là (r × d)(d) tốn 2·r·d = 65.536; B nhân vector r chiều tốn 2·d·r = 65.536. Tổng 131.072, ít hơn khoảng 2300 lần.
5. Nhân ma trận có tính kết hợp nên hai cách cho cùng kết quả, nhưng chi phí rất khác. Luôn để “vector đi qua” ma trận hẹp trước, đừng tạo ra ma trận lớn trung gian.

### Bài 11 (Khó) — Xấp xỉ hạng thấp bằng SVD

**Đề.** Tạo ma trận 50 × 40 có ba giá trị kỳ dị lớn (10, 5, 2) cộng nhiễu nhỏ. Dùng `np.linalg.svd` giữ k thành phần đầu, với k = 1, 2, 3, 5. In sai số tương đối ‖W − Wₖ‖ / ‖W‖ và số tham số cần lưu k·(50 + 40). Chọn k nào?

**Lời giải.**

```python
import numpy as np
rng = np.random.default_rng(0)
U, _ = np.linalg.qr(rng.standard_normal((50, 50)))
V, _ = np.linalg.qr(rng.standard_normal((40, 40)))
sig = np.zeros(40); sig[:3] = [10, 5, 2]
W = U[:, :40] @ np.diag(sig) @ V.T + 0.01 * rng.standard_normal((50, 40))

U2, S2, Vt2 = np.linalg.svd(W, full_matrices=False)
print("5 giá trị kỳ dị đầu:", S2[:5].round(4))
for k in [1, 2, 3, 5]:
    Wk = (U2[:, :k] * S2[:k]) @ Vt2[:k]
    err = np.linalg.norm(W - Wk) / np.linalg.norm(W)
    print(f"k={k}: sai số {err:.4f}, tham số {k * (50 + 40)}")
```

Kết quả khi chạy trên sandbox (các chữ số lẻ có thể khác chút ít tuỳ phiên bản NumPy/LAPACK, kết luận không đổi):

```bash
5 giá trị kỳ dị đầu: [10.0159  5.0103  1.9951  0.119   0.1187]
k=1: sai số 0.4751, tham số 90
k=2: sai số 0.1788, tham số 180
k=3: sai số 0.0353, tham số 270
k=5: sai số 0.0321, tham số 450
```

Chọn k = 3. Sau giá trị thứ ba, các giá trị kỳ dị tụt xuống cỡ 0,12, chỉ còn là nhiễu. Tăng từ k = 3 lên 5 tốn thêm 180 tham số mà sai số gần như không giảm. Ma trận gốc có 2000 số; bản hạng 3 chỉ cần 270 số và sai khoảng 3,5%. Đây là lý do LoRA đặt giả thuyết lượng cập nhật khi fine-tune có hạng thấp.

### Bài 12 (Khó) — Lỗi âm thầm khi chép trọng số

**Đề.** Bạn có W shape (in, out) theo công thức y = xW + b, với in = out = 4. Bạn chép W thẳng vào `weight` của một lớp theo quy ước PyTorch (out, in), tức y = x·weightᵀ + b. Code chạy không lỗi. Kết quả đúng không? Viết code chứng minh và sửa.

**Lời giải.** Với ma trận vuông, W và Wᵀ cùng shape (4, 4), nên không có lỗi shape nào báo ra. Nhưng lớp đang tính xWᵀ thay vì xW: sai âm thầm. Cách sửa là chép Wᵀ vào `weight`, và luôn so với công thức gốc bằng `np.allclose`.

```python
import numpy as np

def linear_forward(x, weight, bias):
    # Quy ước PyTorch: weight shape (out, in), y = x @ weight.T + bias
    return x @ weight.T + bias

rng = np.random.default_rng(1)
W = rng.standard_normal((4, 4))   # W theo công thức y = x W + b, shape (in, out)
b = rng.standard_normal(4)
x = rng.standard_normal((3, 4))
y_dung = x @ W + b

y_sai = linear_forward(x, W, b)       # chép thẳng W vào weight
y_sua = linear_forward(x, W.T, b)     # chép W.T vào weight
print("shape sai:", y_sai.shape, "| khớp:", np.allclose(y_sai, y_dung))
print("shape sửa:", y_sua.shape, "| khớp:", np.allclose(y_sua, y_dung))
```

Kết quả:

```bash
shape sai: (3, 4) | khớp: False
shape sửa: (3, 4) | khớp: True
```

Bài học: khi thử nghiệm, chọn các kích thước khác nhau (ví dụ in = 4, out = 6). Khi đó chép sai sẽ báo lỗi shape ngay, không âm thầm nữa.

### Lỗi thường gặp

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| Hình quay sai chiều hoặc trượt theo trục y trong lab lưới | Viết `P @ M` với điểm là hàng; thực ra áp Mᵀ | Dùng `P @ M.T`; giữ `assert` so với `M @ p` cho từng điểm |
| `ValueError: operands could not be broadcast together with shapes (81,2) (2,2)` | Dùng `*` (nhân từng phần tử) thay vì `@` | Đổi sang `@` |
| Quay 30° mà hình quay một góc kỳ lạ | `np.cos(30)` hiểu 30 là radian | `np.cos(np.deg2rad(30))` |
| Hình vuông sau khi quay trông méo | Trục x và y vẽ với tỉ lệ khác nhau | `ax.set_aspect('equal')` |
| Mọi hàng của kết quả matmul tự viết giống hệt nhau | Khởi tạo `C = [[0.0] * p] * m`: m tham chiếu tới cùng một list | `[[0.0] * p for _ in range(m)]` |
| `IndexError` hoặc số sai chỉ với ma trận không vuông | Nhầm `B[j][k]` với `B[k][j]`, hoặc lấy `len(A)` thay cho `len(A[0])` | Thử với ví dụ 2×3 · 3×2 đã tính tay trước |
| `==` báo `False` dù code đúng | Sai số làm tròn số thực cỡ 1e-13 | `np.allclose` hoặc so `np.max(np.abs(x - y))` với ngưỡng |
| Thời gian đo `@` dao động mạnh | Đo một lần, lần đầu còn tốn chi phí khởi động | Chạy khởi động một lần, lấy trung bình nhiều lần với `time.perf_counter()` |
| Muốn “quay rồi trượt” mà hình ra khác | Viết `R @ H` (trượt trước, quay sau) | Ma trận sát vector chạy trước: `H @ R @ v` |
| `K.T` trên tensor 3 chiều cho shape (d, T, B) | `.T` đảo mọi trục | `np.swapaxes(K, -1, -2)`; PyTorch `K.transpose(-2, -1)` hoặc `K.mT` |
| `np.dot(Q, Kt)` ra shape 4 chiều (B, T, B, T) | `np.dot` không coi trục đầu là batch | Dùng `@`, `np.matmul` hoặc `np.einsum` |
| Bias cộng sai mà không báo lỗi khi T = H | Bias shape (H, 1) thay vì (H,) | `assert b.shape == (H,)`; thử với B, T, C, H khác nhau |
| Tổng trọng số attention mỗi hàng không bằng 1 | Softmax sai trục | Softmax theo `axis=-1` (theo các key) |

## Câu hỏi tự kiểm tra

Mười hai câu. Gập tài liệu, trả lời vào `week02/README.md` bằng lời của bạn, rồi mới so với đáp án mẫu. Đạt khi ít nhất 10/12 câu đúng ý chính. Câu nào sai, đọc lại đúng mục trong bài giảng và viết thêm một ví dụ số nhỏ của riêng bạn.

### Câu 1. Vector có hai cách nhìn nào? Trong LLM dùng cách nhìn nào?

**Đáp án mẫu.** Cách nhìn hình học: vector là mũi tên từ gốc, có hướng và độ dài. Cách nhìn dữ liệu: vector là một danh sách số có thứ tự, mỗi số là một đặc trưng. LLM dùng cả hai: mỗi token là một danh sách vài nghìn số (cách nhìn dữ liệu), nhưng khi nói “hai từ gần nghĩa” ta nghĩ theo hình học: hai mũi tên chỉ gần cùng hướng. Hai phép toán cơ bản là cộng và nhân với một số; residual stream của Transformer là một vector mà mỗi lớp cộng thêm thông tin vào.

### Câu 2. Vì sao chỉ cần biết hai cột của một ma trận 2×2 là biết nó làm gì với mọi vector?

**Đáp án mẫu.** Mọi vector (x, y) viết được thành x·i + y·j. Phép biến đổi tuyến tính giữ được phép cộng và phép nhân với số, nên ảnh của (x, y) là x·(ảnh của i) + y·(ảnh của j). Cột 1 của ma trận chính là ảnh của i, cột 2 là ảnh của j. Ví dụ M = \[\[0, −1\], \[1, 0\]\] đưa i tới (0, 1) và j tới (−1, 0), nên M là phép quay 90°. Đây là lý do M·v được đọc là “tổ hợp các cột của M với hệ số là các phần tử của v”.

### Câu 3. Nêu ba cách nhìn phép nhân C = AB. Mỗi cách hữu ích khi nào?

**Đáp án mẫu.** Cách 1, hàng–cột: Cᵢⱼ là tích vô hướng của hàng i của A với cột j của B; dùng khi tính tay hoặc viết ba vòng for. Cách 2, theo cột: cột j của C là tổ hợp các cột của A với hệ số là cột j của B; dùng khi đọc kết quả là tổ hợp tuyến tính; bản theo hàng (hàng i của C là tổ hợp các hàng của B) chính là attn @ v trộn các vector value, mỗi hàng của v là một token. Cách 3, ghép biến đổi: AB là áp B trước rồi A sau; dùng khi hiểu vì sao nhiều lớp tuyến tính xếp liền không có hàm kích hoạt thì chỉ bằng một lớp. Ba cách cho cùng một con số; chỉ khác góc nhìn.

### Câu 4. Vì sao AB nói chung khác BA? Cho một ví dụ bằng phép biến đổi.

**Đáp án mẫu.** AB là “B trước, A sau”, BA là “A trước, B sau”; làm hai việc theo thứ tự khác nhau thường cho kết quả khác. Ví dụ quay 90° R = \[\[0, −1\], \[1, 0\]\] và trượt H = \[\[1, 1\], \[0, 1\]\]: HR = \[\[1, −1\], \[1, 0\]\] còn RH = \[\[0, −1\], \[1, 1\]\]. Với shape không vuông còn rõ hơn: (2×3)(3×2) ra 2×2, đổi thứ tự ra 3×3. Cách kiểm tra nhanh là áp cả hai lên một vector cụ thể như (1, 0).

### Câu 5. `nn.Linear(in_features, out_features)` lưu `weight` với shape gì? Viết công thức đầu ra cho cả batch.

**Đáp án mẫu.** `weight` có shape (out\_features, in\_features): mỗi hàng là trọng số của một nơ-ron đầu ra. Với X shape (batch, in), đầu ra là Y = X·Wᵀ + b, shape (batch, out). Mỗi phần tử Yᵢⱼ là tích vô hướng của mẫu i với nơ-ron j, cộng bias bⱼ. Bias shape (out,) được broadcast cho mọi hàng. Khi chép trọng số từ công thức xW (W shape (in, out)) vào PyTorch phải chép Wᵀ; nếu in = out thì chép nhầm sẽ không báo lỗi.

### Câu 6. Nhân (m×n) với (n×p) tốn bao nhiêu FLOPs? Vì sao có số 2? Nếu nhân đôi N của hai ma trận vuông N×N thì thời gian thay đổi thế nào?

**Đáp án mẫu.** Kết quả có m·p phần tử, mỗi phần tử là tích vô hướng dài n, gồm n phép nhân và khoảng n phép cộng. Tổng cộng khoảng 2·m·n·p FLOPs; số 2 đến từ cặp nhân–cộng. Với N×N nhân N×N, số FLOPs là 2N³, nên nhân đôi N thì số phép tính tăng 8 lần. Thời gian đo thật thường tăng gần 8 lần với N lớn, nhưng với N nhỏ thì chi phí gọi hàm và bộ nhớ đệm làm tỉ lệ lệch; con số trên máy bạn sẽ khác.

### Câu 7. Dấu của tích vô hướng a · b nói gì về hai vector? Nêu công thức liên hệ với góc.

**Đáp án mẫu.** a · b = ‖a‖·‖b‖·cosθ. Độ dài luôn dương nên dấu do cosθ quyết định. Dương: góc nhỏ hơn 90°, hai vector cùng phía. Bằng 0: vuông góc. Âm: góc lớn hơn 90°, ngược phía. Ví dụ (1, 2, 2) · (2, −2, 1) = 0 nên hai vector vuông góc. Trong attention, điểm q · k càng lớn thì token đó càng được chú ý.

### Câu 8. Cosine similarity khác tích vô hướng ở đâu? Khi nào dùng cái nào?

**Đáp án mẫu.** Cosine là tích vô hướng chia cho tích hai độ dài, nên luôn nằm trong \[−1, 1\] và không đổi khi phóng to một vector. Tích vô hướng thì phụ thuộc cả hướng lẫn độ dài: nhân vector mèo với 10 thì mèo · chó tăng 10 lần, còn cosine vẫn 8/9. Dùng cosine khi chỉ quan tâm “nghĩa giống nhau”, ví dụ tìm kiếm bằng embedding. Attention dùng tích vô hướng (có chia √d), vì model có thể học cách dùng cả độ dài. Chuẩn hoá hai vector về độ dài 1 trước thì tích vô hướng chính là cosine.

### Câu 9. Chuẩn L2 đo gì? RMSNorm trong Llama dùng ý tưởng này thế nào?

**Đáp án mẫu.** Chuẩn L2 là độ dài của vector: căn bậc hai của tổng bình phương các phần tử, ví dụ ‖(3, 4)‖ = 5. Chia vector cho chuẩn của nó cho vector đơn vị cùng hướng. RMSNorm chia mỗi vector token cho căn bậc hai của trung bình bình phương (bằng chuẩn L2 chia √d), rồi nhân với một vector trọng số học được. Mục đích là giữ độ lớn của vector ổn định qua hàng chục lớp, tránh số nổ to hoặc teo về 0.

### Câu 10. Với tensor 3 chiều K shape (B, T, d), vì sao không dùng `K.T`? Viết đúng cách lấy Kᵀ.

**Đáp án mẫu.** Trong NumPy, `.T` đảo ngược **mọi** trục, nên (B, T, d) thành (d, T, B): trục batch bị đẩy xuống cuối. Ta chỉ muốn đổi chỗ hai trục cuối để có (B, d, T), rồi Q Kᵀ mới ra (B, T, T). NumPy viết `np.swapaxes(K, -1, -2)` hoặc `K.transpose(0, 2, 1)`; PyTorch viết `K.transpose(-2, -1)` hoặc `K.mT`. Nếu B, T, d tình cờ bằng nhau, dùng sai `.T` có thể không báo lỗi, nên khi thử nên chọn các kích thước khác nhau.

### Câu 11. Đi qua chuỗi shape của attention một đầu với X shape (B, T, C). Vì sao chi phí tăng theo bình phương độ dài ngữ cảnh?

**Đáp án mẫu.** Q, K, V = X·W\_Q, X·W\_K, X·W\_V, mỗi cái shape (B, T, d). Điểm S = Q Kᵀ / √d có shape (B, T, T): mỗi token chấm điểm với mọi token. Softmax theo trục cuối giữ shape (B, T, T); nhân V ra lại (B, T, d). Ma trận điểm có T × T phần tử, nên cả bộ nhớ lẫn FLOPs của bước này tăng theo T². Ví dụ T = 8192 ở float32 là 8192² × 4 byte ≈ 268 MB cho một đầu của một câu; nhân đôi T thì gấp 4. Đây là lý do các lab đầu tư vào FlashAttention và các biến thể attention cho ngữ cảnh dài.

### Câu 12. SVD cho biết gì về một ma trận? Vì sao LoRA chỉ cần hạng r nhỏ?

**Đáp án mẫu.** SVD viết W = UΣVᵀ: một phép quay, một phép co giãn theo các giá trị kỳ dị xếp giảm dần, rồi một phép quay nữa. Giá trị kỳ dị lớn ứng với hướng quan trọng; giữ k giá trị đầu cho xấp xỉ hạng k tốt nhất và chỉ cần lưu k·(m + n) số thay vì m·n. Bài 11 cho thấy ma trận 50×40 có ba hướng mạnh được xấp xỉ bằng 270 số với sai số khoảng 3,5%. LoRA giả thuyết lượng thay đổi trọng số khi fine-tune cũng có ít hướng quan trọng như vậy, nên viết nó thành BA với r nhỏ. Với d = 4096 và r = 8, số tham số cần train giảm 256 lần, đủ nhỏ để fine-tune trên GPU 8 GB ở tuần 13.

### Nguồn đọc thêm

- [3Blue1Brown — Essence of Linear Algebra](https://www.youtube.com/playlist?list=PLZHQObOWTQDPD3MizzM2xVFitgF8hE_ab): chương 1–4 (vector, tổ hợp tuyến tính, ma trận là phép biến đổi, nhân ma trận là ghép biến đổi), chương 9 (dot product), chương 14 (vector riêng, tuỳ chọn).
- [d2l.ai mục 2.1 Data Manipulation](https://d2l.ai/chapter_preliminaries/ndarray.html) và [mục 2.3 Linear Algebra](https://d2l.ai/chapter_preliminaries/linear-algebra.html): chọn tab PyTorch, đọc code và giải thích.
- [NumPy Broadcasting](https://numpy.org/doc/stable/user/basics.broadcasting.html): quy tắc ghép chiều batch khi dùng `@`.
- [Vaswani và cộng sự, Attention Is All You Need (2017)](https://arxiv.org/abs/1706.03762): công thức softmax(QKᵀ/√d)V ở mục 3.2.
- [Hu và cộng sự, LoRA: Low-Rank Adaptation of Large Language Models (2021)](https://arxiv.org/abs/2106.09685): đọc phần giới thiệu và mục phương pháp, chuẩn bị cho tuần 13.
