/* Harness chấm A7 — KHÔNG sửa. Mỗi test chạy trong process con riêng để một test treo không kéo theo test khác. */
#define _GNU_SOURCE
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include "monitor.h"

static void ms(int m) { struct timespec t = {m / 1000, (m % 1000) * 1000000L}; nanosleep(&t, NULL); }
#define FAIL(...) do { printf(__VA_ARGS__); printf("\n"); exit(1); } while (0)

/* ---------- bounded buffer ---------- */
#define P 4
#define C 4
#define PER 50000
static bbuf_t *B; static long csum[C], ccnt[C];
static void *prod(void *a) { long id = (long) a; for (long i = 0; i < PER; i++) bb_put(B, id * PER + i + 1); return NULL; }
static void *cons(void *a) { long id = (long) a, v; while (bb_get(B, &v) == 0) { csum[id] += v; ccnt[id]++; } return NULL; }
static void t_bbuf(void) {
    B = bb_create(8); if (!B) FAIL("bb_create trả NULL");
    pthread_t pt[P], ct[C];
    for (long i = 0; i < C; i++) pthread_create(&ct[i], NULL, cons, (void *) i);
    for (long i = 0; i < P; i++) pthread_create(&pt[i], NULL, prod, (void *) i);
    for (int i = 0; i < P; i++) pthread_join(pt[i], NULL);
    bb_close(B);
    for (int i = 0; i < C; i++) pthread_join(ct[i], NULL);
    long n = 0, s = 0, N = (long) P * PER;
    for (int i = 0; i < C; i++) { n += ccnt[i]; s += csum[i]; }
    if (n != N || s != N * (N + 1) / 2) FAIL("nhận %ld/%ld phần tử, tổng %ld (mong đợi %ld) — mất/trùng phần tử", n, N, s, N * (N + 1) / 2);
    bb_destroy(B);
}
/* Mesa: nhiều consumer tranh nhau một buffer 1 chỗ — dùng if thay vì while sẽ lấy từ buffer rỗng */
#define MC 8
#define MN 300000
static long mseen[MC], msum[MC];
static void *mcons(void *a) { long id = (long) a, v; while (bb_get(B, &v) == 0) { if (v <= 0 || v > MN) { printf("lấy ra giá trị rác %ld", v); exit(1); } mseen[id]++; msum[id] += v; } return NULL; }
static void *mprod(void *a) { (void) a; for (long i = 1; i <= MN; i++) bb_put(B, i); return NULL; }
static void t_bbuf_mesa(void) {
    B = bb_create(1); pthread_t c[MC], p;
    for (long i = 0; i < MC; i++) pthread_create(&c[i], NULL, mcons, (void *) i);
    pthread_create(&p, NULL, mprod, NULL); pthread_join(p, NULL); bb_close(B);
    for (int i = 0; i < MC; i++) pthread_join(c[i], NULL);
    long n = 0, s = 0; for (int i = 0; i < MC; i++) { n += mseen[i]; s += msum[i]; }
    if (n != MN || s != (long) MN * (MN + 1) / 2) FAIL("nhận %ld/%d phần tử — kiểm tra lại điều kiện chờ (while, không phải if)", n, MN);
}
static void *one_get(void *a) { long v; return (void *) (long) bb_get((bbuf_t *) a, &v); }
static void t_bbuf_close(void) {
    bbuf_t *b = bb_create(2); bb_put(b, 7); bb_put(b, 8);
    long v; if (bb_get(b, &v) || v != 7) FAIL("FIFO: lấy ra %ld thay vì 7", v);
    bb_close(b);
    if (bb_get(b, &v) || v != 8) FAIL("sau close vẫn phải lấy được phần tử còn lại (8), nhận %ld", v);
    if (bb_get(b, &v) != -1) FAIL("close + rỗng phải trả -1");
    bbuf_t *e = bb_create(1); pthread_t t; pthread_create(&t, NULL, one_get, e); ms(200); bb_close(e);
    void *r; pthread_join(t, &r); if ((long) r != -1) FAIL("consumer đang chờ phải được đánh thức và nhận -1 khi close");
}
static volatile int put_done;
static void *put_one(void *a) { (void) a; bb_put(B, 2); put_done = 1; return NULL; }
static void t_bbuf_blocks(void) {   /* put vào buffer đầy phải chặn, không quay vòng tốn CPU */
    B = bb_create(1); if (!B) FAIL("bb_create trả NULL"); bb_put(B, 1);
    pthread_t t; pthread_create(&t, NULL, put_one, NULL);
    clock_t c0 = clock(); ms(300); double cpu = (double) (clock() - c0) / CLOCKS_PER_SEC;
    if (put_done) FAIL("bb_put vào buffer đầy không chặn");
    if (cpu > 0.15) FAIL("producer chờ chỗ trống nhưng tốn %.2fs CPU — đang busy-wait?", cpu);
    long v; if (bb_get(B, &v) || v != 1) FAIL("bb_get sai");
    pthread_join(t, NULL); if (!put_done) FAIL("producer không được đánh thức");
}
/* ---------- readers/writers ---------- */
static rwlock_t *L; static volatile int readers, writers, maxreaders, bad, stop; static pthread_mutex_t m = PTHREAD_MUTEX_INITIALIZER;
static void *reader(void *a) { (void) a; while (!stop) { rw_rlock(L); pthread_mutex_lock(&m); readers++; if (writers) bad = 1; if (readers > maxreaders) maxreaders = readers; pthread_mutex_unlock(&m);
    usleep(200); pthread_mutex_lock(&m); readers--; pthread_mutex_unlock(&m); rw_runlock(L); } return NULL; }
static void *writer(void *a) { (void) a; for (int i = 0; i < 200; i++) { rw_wlock(L); pthread_mutex_lock(&m); writers++; if (writers > 1 || readers) bad = 1; pthread_mutex_unlock(&m);
    usleep(50); pthread_mutex_lock(&m); writers--; pthread_mutex_unlock(&m); rw_wunlock(L); usleep(100); } return NULL; }
static void t_rw(void) {
    L = rw_create(); if (!L) FAIL("rw_create trả NULL");
    pthread_t r[6], w[2]; for (int i = 0; i < 6; i++) pthread_create(&r[i], NULL, reader, NULL);
    for (int i = 0; i < 2; i++) pthread_create(&w[i], NULL, writer, NULL);
    for (int i = 0; i < 2; i++) pthread_join(w[i], NULL);
    stop = 1; for (int i = 0; i < 6; i++) pthread_join(r[i], NULL);
    if (bad) FAIL("vi phạm: writer chạy cùng reader/writer khác");
    if (maxreaders < 2) FAIL("reader không bao giờ chạy song song (max %d) — lock quá chặt", maxreaders);
}
static volatile int wdone;
static void *w_once(void *a) { (void) a; rw_wlock(L); wdone = 1; rw_wunlock(L); return NULL; }
static void *r_hold(void *a) { (void) a; rw_rlock(L); ms(300); rw_runlock(L); return NULL; }
static void *r_late(void *a) { (void) a; rw_rlock(L); if (!wdone) bad = 1; rw_runlock(L); return NULL; }
static void t_rw_writer_pref(void) {
    L = rw_create(); if (!L) FAIL("rw_create trả NULL"); bad = 0; wdone = 0;
    pthread_t a, w, b; pthread_create(&a, NULL, r_hold, NULL); ms(50);
    pthread_create(&w, NULL, w_once, NULL); ms(50);           /* writer đang chờ reader a */
    if (wdone) FAIL("writer vào được khi reader đang giữ lock");
    pthread_create(&b, NULL, r_late, NULL);                    /* reader mới phải chờ writer */
    pthread_join(a, NULL); pthread_join(w, NULL); pthread_join(b, NULL);
    if (bad) FAIL("reader đến sau vẫn vượt mặt writer đang chờ — chưa ưu tiên writer");
}
/* ---------- barrier ---------- */
#define BN 6
#define ROUNDS 2000
static barrier_t *BR; static volatile int phase[BN]; static volatile int barbad;
static void *bw(void *a) { long id = (long) a; for (int r = 0; r < ROUNDS; r++) { phase[id] = r; bar_wait(BR);
    for (int j = 0; j < BN; j++) if (phase[j] < r) barbad = 1; bar_wait(BR); } return NULL; }
static void t_barrier(void) {
    BR = bar_create(BN); if (!BR) FAIL("bar_create trả NULL");
    pthread_t t[BN]; for (long i = 0; i < BN; i++) pthread_create(&t[i], NULL, bw, (void *) i);
    for (int i = 0; i < BN; i++) pthread_join(t[i], NULL);
    if (barbad) FAIL("có thread vượt barrier trước khi mọi thread tới");
}
int main(int argc, char **argv) {
    if (argc < 2) return 2;
    setvbuf(stdout, NULL, _IONBF, 0);
    if (!strcmp(argv[1], "bbuf")) t_bbuf();
    else if (!strcmp(argv[1], "bbuf_close")) t_bbuf_close();
    else if (!strcmp(argv[1], "bbuf_mesa")) t_bbuf_mesa();
    else if (!strcmp(argv[1], "bbuf_blocks")) t_bbuf_blocks();
    else if (!strcmp(argv[1], "rw")) t_rw();
    else if (!strcmp(argv[1], "rw_pref")) t_rw_writer_pref();
    else if (!strcmp(argv[1], "barrier")) t_barrier();
    else return 2;
    return 0;
}
