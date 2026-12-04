/*
 * A11 — httpserver. Giao kèo để grader chấm (tham khảo HW3 HTTP của CS162):
 *
 *   ./httpserver --files DIR --port P [--num-threads N]
 *   ./httpserver --proxy HOST:PORT --port P [--num-threads N]
 *
 *  - Chỉ cần GET, trả lời kiểu HTTP/1.0 (đóng kết nối sau mỗi response).
 *  - File: 200 + Content-Type theo đuôi (.html text/html, .txt text/plain, .css text/css, .js application/javascript,
 *    .png image/png, .jpg/.jpeg image/jpeg, còn lại application/octet-stream) + Content-Length đúng.
 *  - Thư mục: có index.html thì trả nó; không thì trả trang HTML liệt kê, mỗi mục là <a href="tên">.
 *  - Không có: 404. Đường dẫn chứa ".." phải bị từ chối (403 hoặc 404) — không được đọc ra ngoài DIR.
 *  - --num-threads N > 0: thread pool N thread lấy kết nối từ hàng đợi (bounded buffer A7). N = 0/không có: tuỳ bạn.
 *  - --proxy: chuyển tiếp byte hai chiều giữa client và HOST:PORT cho tới khi một bên đóng.
 *  - Request rác không được làm sập server; client đóng sớm không được làm sập server (SIGPIPE).
 */
#include <stdio.h>

int main(int argc, char **argv) {
    (void) argc; (void) argv;
    /* TODO */
    return 1;
}
