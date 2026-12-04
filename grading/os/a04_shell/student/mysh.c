/*
 * A4 — mysh: shell tối giản. Giao kèo để grader chấm:
 *  - Đọc lệnh từng dòng từ stdin. Nếu stdin KHÔNG phải terminal: không in prompt, không job control.
 *    Nếu là terminal: in prompt tuỳ ý, Ctrl+C / Ctrl+Z chỉ tác động lên job đang chạy, shell sống tiếp.
 *  - Token cách nhau bởi khoảng trắng; các toán tử cũng cách bằng khoảng trắng:  |  <  >  >>  2>
 *    (Tuỳ chọn: hỗ trợ "chuỗi trong ngoặc kép".)
 *  - Built-in: exit [code], pwd, cd [dir] (không tham số → $HOME), help.
 *  - Lệnh ngoài: có '/' thì chạy trực tiếp, không thì TỰ tìm trong $PATH (không dùng execvp/execlp).
 *    Không tìm thấy → in lỗi ra stderr và chạy tiếp dòng sau.
 *  - Pipeline nhiều tầng; không được rò fd (process con chỉ thấy fd 0, 1, 2).
 *  - Shell chờ mọi process của pipeline kết thúc rồi mới đọc dòng tiếp theo.
 */
#include <stdio.h>

int main(void) {
    /* TODO */
    return 0;
}
