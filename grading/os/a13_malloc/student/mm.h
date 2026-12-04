/* A13 — allocator của bạn. KHÔNG đổi chữ ký. Lấy bộ nhớ CHỈ bằng mem_sbrk() (memlib.h), không gọi malloc/sbrk/mmap. */
#ifndef MM_H
#define MM_H
#include <stddef.h>
int mm_init(void);                       /* gọi một lần trước mọi thao tác (sau mỗi lần heap bị reset); 0 = OK */
void *mm_malloc(size_t size);            /* căn lề 16 byte; size 0 → NULL */
void mm_free(void *ptr);                 /* free(NULL) không làm gì */
void *mm_realloc(void *ptr, size_t size);/* ptr NULL → malloc; size 0 → free + NULL; giữ nguyên dữ liệu min(cũ, mới) */
#endif
