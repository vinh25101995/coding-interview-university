/* Mô phỏng sbrk trên một vùng nhớ 64MB riêng — để grader đo kích thước heap chính xác. KHÔNG sửa. */
#ifndef MEMLIB_H
#define MEMLIB_H
#include <stddef.h>
#include <stdint.h>
void mem_init(void);
void mem_reset(void);
void *mem_sbrk(intptr_t incr);      /* như sbrk: trả brk cũ, hoặc (void *) -1 khi hết 64MB; chỉ nhận incr >= 0 */
void *mem_heap_lo(void);
void *mem_heap_hi(void);            /* byte cuối cùng đang thuộc heap */
size_t mem_heapsize(void);
#endif
