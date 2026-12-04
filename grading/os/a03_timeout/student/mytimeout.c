/*
 * A3 — mytimeout N CMD [ARG...]
 *   Chạy CMD (tìm theo PATH). Quá N giây → gửi SIGTERM; nếu sau thêm 2 giây vẫn chưa thoát → SIGKILL.
 *   Mã thoát:
 *     - CMD tự kết thúc: trả đúng exit code của nó (bị signal S giết → 128 + S)
 *     - hết giờ, CMD chết vì SIGTERM → 124
 *     - hết giờ, phải dùng SIGKILL → 137
 *     - không tìm thấy CMD → 127 (in lỗi ra stderr)
 *     - sai cú pháp → 125
 *   Không được busy-wait (gợi ý: alarm()/sigaction, hoặc waitpid + sleep ngắn, hoặc sigtimedwait).
 */
#include <stdio.h>

int main(int argc, char **argv) {
    (void) argc; (void) argv;
    /* TODO */
    return 125;
}
