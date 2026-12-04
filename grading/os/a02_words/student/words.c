/*
 * A2 — words FILE...  : đếm tần suất từ.
 * Từ = dãy liên tiếp dài nhất các chữ cái ASCII [A-Za-z], chuyển về chữ thường; mọi byte khác là dấu phân cách.
 * Output: mỗi dòng "<count> <word>\n", sắp theo count giảm dần, đồng hạng thì theo word tăng dần (strcmp).
 * Không có file nào → đọc stdin. Không mở được file → in lỗi ra stderr, exit 1.
 * Dùng intrusive list trong list.h để lưu struct word_count { char *word; int count; struct list_elem elem; }.
 */
#include <stdio.h>
#include "list.h"

int main(int argc, char **argv) {
    (void) argc; (void) argv;
    /* TODO */
    return 0;
}
