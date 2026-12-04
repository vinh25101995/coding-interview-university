/*
 * A6 — Bốn loại lock tự cài (OS.md §5). Bạn được sửa NỘI DUNG các struct, KHÔNG đổi tên kiểu/hàm.
 * Chỉ dùng C11 <stdatomic.h> (và syscall futex cho futex_mutex) — không dùng pthread_mutex bên trong.
 */
#ifndef LOCKS_H
#define LOCKS_H
#include <stdatomic.h>

/* 1. Spinlock test-and-set */
typedef struct { atomic_flag f; } spin_t;
void spin_init(spin_t *l);
void spin_lock(spin_t *l);
void spin_unlock(spin_t *l);

/* 2. Test-and-test-and-set + exponential backoff */
typedef struct { atomic_int v; } ttas_t;
void ttas_init(ttas_t *l);
void ttas_lock(ttas_t *l);
void ttas_unlock(ttas_t *l);

/* 3. Ticket lock (FIFO, công bằng) */
typedef struct { atomic_uint next_ticket; atomic_uint now_serving; } ticket_t;
void ticket_init(ticket_t *l);
void ticket_lock(ticket_t *l);
void ticket_unlock(ticket_t *l);

/* 4. Mutex dựa trên futex: không tranh chấp → 0 syscall; tranh chấp → NGỦ bằng FUTEX_WAIT, không quay vòng */
typedef struct { atomic_int state; } fmutex_t;
void fmutex_init(fmutex_t *l);
void fmutex_lock(fmutex_t *l);
void fmutex_unlock(fmutex_t *l);
#endif
