/* Harness chấm A6 — KHÔNG sửa. In "RESULT\t<tên>\t<điểm>\tPASS|FAIL\t<ghi chú>". */
#define _GNU_SOURCE
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <time.h>
#include <unistd.h>
#include "locks.h"

static int T; static long ITERS;
static volatile long counter; static volatile int in_cs; static volatile int violations;

#define DEF(name, type) \
  static type g_##name; \
  static void *w_##name(void *a) { (void) a; for (long i = 0; i < ITERS; i++) { name##_lock(&g_##name); \
      if (in_cs++ != 0) { violations++; } long c = counter; for (volatile int k = 0; k < 30; k++) { } counter = c + 1; in_cs--; name##_unlock(&g_##name); } return NULL; } \
  static void t_##name(int pts) { name##_init(&g_##name); counter = 0; in_cs = 0; violations = 0; pthread_t th[64]; \
      for (int i = 0; i < T; i++) { pthread_create(&th[i], NULL, w_##name, NULL); } for (int i = 0; i < T; i++) { pthread_join(th[i], NULL); } \
      int ok = counter == T * ITERS && violations == 0; \
      printf("RESULT\t%s: loại trừ lẫn nhau (%d thread x %ld)\t%d\t%s\tcounter=%ld/%ld, vi phạm=%d\n", #name, T, ITERS, pts, ok ? "PASS" : "FAIL", counter, T * ITERS, violations); fflush(stdout); }
DEF(spin, spin_t)
DEF(ttas, ttas_t)
DEF(ticket, ticket_t)
DEF(fmutex, fmutex_t)

static double cpu_now(void) { struct rusage u; getrusage(RUSAGE_SELF, &u); return u.ru_utime.tv_sec + u.ru_stime.tv_sec + (u.ru_utime.tv_usec + u.ru_stime.tv_usec) / 1e6; }
static fmutex_t held; static volatile int got;
static void *waiter(void *a) { (void) a; fmutex_lock(&held); __atomic_add_fetch(&got, 1, __ATOMIC_SEQ_CST); fmutex_unlock(&held); return NULL; }

static void t_futex_sleeps(int pts) {
    fmutex_init(&held); got = 0; fmutex_lock(&held);
    pthread_t th[4]; double c0 = cpu_now();
    for (int i = 0; i < 4; i++) pthread_create(&th[i], NULL, waiter, NULL);
    struct timespec ts = {0, 400 * 1000 * 1000}; nanosleep(&ts, NULL);
    double spent = cpu_now() - c0;
    int early = got;
    fmutex_unlock(&held);
    for (int i = 0; i < 4; i++) pthread_join(th[i], NULL);
    int ok = spent < 0.25 && got == 4 && early == 0;
    printf("RESULT\tfmutex: thread chờ phải NGỦ (4 thread chờ 400ms)\t%d\t%s\tCPU khi chờ %.2fs; %d thread lọt vào khi lock đang bị giữ; %d/4 lấy được lock sau khi nhả\n", pts, ok ? "PASS" : "FAIL", spent, early, got);
    fflush(stdout);
}

static void t_uncontended(void) {   /* chạy riêng dưới strace để đếm syscall futex */
    fmutex_t m; fmutex_init(&m);
    for (int i = 0; i < 1000000; i++) { fmutex_lock(&m); fmutex_unlock(&m); }
}

int main(int argc, char **argv) {
    if (argc > 1 && !strcmp(argv[1], "uncontended")) {
        T = 2; ITERS = 20000; t_fmutex(0);                    /* phải loại trừ đúng trước đã */
        if (counter != T * ITERS || violations) return 3;
        t_uncontended(); return 0; }
    long n = sysconf(_SC_NPROCESSORS_ONLN);
    T = n >= 4 ? 4 : (n >= 2 ? (int) n : 2);
    ITERS = argc > 1 ? atol(argv[1]) : 100000;
    if (argc > 2 && !strcmp(argv[2], "ticket")) { t_ticket(2); return 0; }
    t_spin(2); t_ttas(2); t_fmutex(2); t_futex_sleeps(3);
    return 0;
}
