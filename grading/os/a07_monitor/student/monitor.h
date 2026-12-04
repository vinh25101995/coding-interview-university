/*
 * A7 — Monitor: chỉ dùng pthread_mutex_t + pthread_cond_t (không semaphore, không atomic).
 * KHÔNG đổi chữ ký hàm. Định nghĩa các struct trong monitor.c.
 */
#ifndef MONITOR_H
#define MONITOR_H

/* Bounded buffer N phần tử */
typedef struct bbuf bbuf_t;
bbuf_t *bb_create(int capacity);
void bb_put(bbuf_t *b, long v);          /* chặn khi đầy; put sau khi close là lỗi lập trình (không cần xử lý) */
int bb_get(bbuf_t *b, long *out);        /* chặn khi rỗng; trả 0 khi lấy được, -1 khi buffer đã close VÀ rỗng */
void bb_close(bbuf_t *b);                /* đánh thức mọi consumer đang chờ */
void bb_destroy(bbuf_t *b);

/* Readers/writers, ƯU TIÊN WRITER: reader mới phải chờ nếu có writer đang chờ */
typedef struct rwlock rwlock_t;
rwlock_t *rw_create(void);
void rw_rlock(rwlock_t *l);
void rw_runlock(rwlock_t *l);
void rw_wlock(rwlock_t *l);
void rw_wunlock(rwlock_t *l);
void rw_destroy(rwlock_t *l);

/* Barrier dùng lại được cho n thread */
typedef struct barrier barrier_t;
barrier_t *bar_create(int n);
void bar_wait(barrier_t *b);
void bar_destroy(barrier_t *b);
#endif
