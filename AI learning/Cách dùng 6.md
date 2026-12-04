# Bài giảng Chặng 6 — AI engineering: đưa LLM vào hệ thống thật (tuần 21–26)

Nov 20, 2026 · @vinh25101995

Chặng 1–5 dạy model hoạt động thế nào và cách đo nó trên một máy. Chặng 6 dạy phần còn lại của nghề AI engineer: phục vụ model cho nhiều người dùng, ép model trả về dữ liệu có cấu trúc, nối model với hệ thống qua tool và MCP, tích hợp vào Spring Boot, RAG có phân quyền, và vận hành có quan sát, có eval liên tục. Ví dụ xuyên suốt là một hệ thống bán hàng mẫu tên ShopVN: các service Spring Boot (order-service, support-service), Postgres, Kafka. Nếu hệ thống của bạn khác, thay tên service và bảng; cách làm giữ nguyên.

| Phần trong mỗi tab | Dùng ở buổi | Cách học |
| --- | --- | --- |
| Tổng quan tuần | Đầu buổi 1 | Đọc 10 phút, chuẩn bị máy |
| Bài giảng 1 | Buổi 1 | Đọc kỹ, tự gõ lại code, tự tính lại ví dụ số |
| Bài giảng 2 | Buổi 2 | Như trên |
| Hướng dẫn lab | Buổi 3 | Làm theo từng bước, ghi số thật vào bảng |
| Bài tập có lời giải | Buổi 4 | Tự làm trước, đối chiếu sau |
| Câu hỏi tự kiểm tra | Cuối buổi 4 | Trả lời không nhìn tài liệu |

Máy: PC RTX 5060 8 GB (Windows, dùng WSL2 cho vLLM), Mac M3 cho phần viết code Java và chạy model nhỏ. Tuần 26 là dự án tích hợp và cổng 6.
