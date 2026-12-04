/* Harness chấm A13 — KHÔNG sửa. Mỗi test chạy trong một process riêng: ./test_mm <tên test> */
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "memlib.h"
#include "mm.h"

#define FAIL(...) do { printf(__VA_ARGS__); printf("\n"); exit(1); } while (0)
static void fill(void *p, size_t n, unsigned tag) { unsigned char *c = p; for (size_t i = 0; i < n; i++) c[i] = (unsigned char) (tag * 131 + i); }
static int check(void *p, size_t n, unsigned tag) { unsigned char *c = p; for (size_t i = 0; i < n; i++) if (c[i] != (unsigned char) (tag * 131 + i)) return 0; return 1; }
static void in_heap(void *p, size_t n) { if ((char *) p < (char *) mem_heap_lo() || (char *) p + n - 1 > (char *) mem_heap_hi()) FAIL("con trỏ %p nằm ngoài heap (có dùng mem_sbrk không?)", p); }

static void t_basic(void) {
    size_t sz[] = {1, 7, 16, 17, 100, 1000, 4095, 4096, 10000, 123456};
    void *p[10];
    for (int i = 0; i < 10; i++) { p[i] = mm_malloc(sz[i]); if (!p[i]) FAIL("mm_malloc(%zu) trả NULL", sz[i]);
        if ((uintptr_t) p[i] % 16) FAIL("mm_malloc(%zu) không căn lề 16: %p", sz[i], p[i]); in_heap(p[i], sz[i]); fill(p[i], sz[i], i); }
    for (int i = 0; i < 10; i++) if (!check(p[i], sz[i], i)) FAIL("dữ liệu khối %d bị ghi đè — các khối chồng lên nhau?", i);
    for (int i = 0; i < 10; i += 2) mm_free(p[i]);
    for (int i = 1; i < 10; i += 2) if (!check(p[i], sz[i], i)) FAIL("free khối khác làm hỏng khối %d", i);
}
static void t_edge(void) {
    if (mm_malloc(0) != NULL) FAIL("mm_malloc(0) phải trả NULL");
    mm_free(NULL);
    char *p = mm_realloc(NULL, 50); if (!p) FAIL("realloc(NULL, 50) phải như malloc"); fill(p, 50, 3);
    p = mm_realloc(p, 5000); if (!p || !check(p, 50, 3)) FAIL("realloc lớn hơn phải giữ dữ liệu cũ");
    fill(p, 5000, 4); p = mm_realloc(p, 20); if (!p || !check(p, 20, 4)) FAIL("realloc nhỏ hơn phải giữ phần đầu");
    if (mm_realloc(p, 0) != NULL) FAIL("realloc(p, 0) phải free và trả NULL");
}
static void t_reuse(void) {
    void *p[1000];
    for (int i = 0; i < 1000; i++) p[i] = mm_malloc(1000);
    size_t h1 = mem_heapsize();
    for (int i = 0; i < 1000; i++) mm_free(p[i]);
    for (int i = 0; i < 1000; i++) if (!(p[i] = mm_malloc(1000))) FAIL("malloc thất bại lần 2");
    if (mem_heapsize() > h1 + h1 / 10) FAIL("heap phình từ %zu lên %zu dù đã free hết — không tái dùng khối trống?", h1, mem_heapsize());
}
static void t_coalesce(void) {
    void *p[100];
    for (int i = 0; i < 100; i++) p[i] = mm_malloc(1024);
    void *guard = mm_malloc(16); (void) guard;
    size_t h1 = mem_heapsize();
    for (int i = 0; i < 100; i += 2) mm_free(p[i]);
    for (int i = 1; i < 100; i += 2) mm_free(p[i]);
    void *big = mm_malloc(90 * 1024); if (!big) FAIL("malloc 90KB trả NULL");
    if (mem_heapsize() > h1 + 8192) FAIL("heap tăng %zu byte cho khối 90KB dù có ~100KB trống liền kề — chưa gộp khối (coalesce)?", mem_heapsize() - h1);
}
#define SLOTS 2000
static void t_trace(int ops, double min_util, int report_only) {
    static void *p[SLOTS]; static size_t n[SLOTS]; memset(p, 0, sizeof p);
    unsigned seed = 42; size_t live = 0, peak = 0;
    for (int k = 0; k < ops; k++) {
        seed = seed * 1103515245u + 12345u; int i = (seed >> 8) % SLOTS;
        seed = seed * 1103515245u + 12345u; unsigned r = seed >> 8;
        if (p[i]) {
            if (!check(p[i], n[i], i)) FAIL("op %d: dữ liệu khối %d bị hỏng", k, i);
            if (r % 4 == 0) { size_t m = 1 + r % (r % 7 == 0 ? 20000 : 600); void *q = mm_realloc(p[i], m); if (!q) FAIL("realloc NULL");
                live = live - n[i] + m; size_t keep = n[i] < m ? n[i] : m; if (!check(q, keep, i)) FAIL("realloc làm mất dữ liệu"); p[i] = q; n[i] = m; fill(q, m, i); }
            else { mm_free(p[i]); live -= n[i]; p[i] = NULL; }
        } else {
            size_t m = 1 + r % (r % 9 == 0 ? 30000 : 500); p[i] = mm_malloc(m); if (!p[i]) FAIL("malloc(%zu) NULL", m);
            if ((uintptr_t) p[i] % 16) FAIL("không căn lề 16"); in_heap(p[i], m); n[i] = m; live += m; fill(p[i], m, i);
        }
        if (live > peak) peak = live;
    }
    double util = (double) peak / mem_heapsize();
    if (report_only) { printf("%.3f\n", util); return; }
    if (util < min_util) FAIL("utilization = %.2f (byte đang dùng lúc đỉnh / kích thước heap) < %.2f — phân mảnh nhiều", util, min_util);
}
static void t_speed(void) {
    struct timespec a, b; clock_gettime(CLOCK_MONOTONIC, &a);
    t_trace(200000, 0, 1);
    clock_gettime(CLOCK_MONOTONIC, &b);
    double s = (b.tv_sec - a.tv_sec) + (b.tv_nsec - a.tv_nsec) / 1e9;
    if (s > 8) FAIL("200k thao tác mất %.1fs", s);
}
int main(int argc, char **argv) {
    setvbuf(stdout, NULL, _IONBF, 0);
    mem_init();
    if (mm_init() != 0) FAIL("mm_init thất bại");
    if (argc < 2) return 2;
    if (!strcmp(argv[1], "basic")) t_basic();
    else if (!strcmp(argv[1], "edge")) t_edge();
    else if (!strcmp(argv[1], "reuse")) t_reuse();
    else if (!strcmp(argv[1], "coalesce")) t_coalesce();
    else if (!strcmp(argv[1], "trace")) t_trace(100000, 0.0, 0);
    else if (!strcmp(argv[1], "util50")) t_trace(100000, 0.50, 0);
    else if (!strcmp(argv[1], "util65")) t_trace(100000, 0.65, 0);
    else if (!strcmp(argv[1], "util")) t_trace(100000, 0, 1);
    else if (!strcmp(argv[1], "speed")) t_speed();
    else return 2;
    return 0;
}
