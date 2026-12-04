/* A2 — intrusive doubly linked list kiểu Pintos/Linux. Tự cài trong list.c. */
#ifndef LIST_H
#define LIST_H
#include <stddef.h>

struct list_elem { struct list_elem *prev, *next; };
struct list { struct list_elem head, tail; };

/* Lấy con trỏ tới struct chứa phần tử list. */
#define list_entry(ELEM, STRUCT, MEMBER) \
    ((STRUCT *) ((char *) (ELEM) - offsetof(STRUCT, MEMBER)))

typedef int list_less_func(const struct list_elem *a, const struct list_elem *b);

void list_init(struct list *l);
struct list_elem *list_begin(struct list *l);
struct list_elem *list_end(struct list *l);
struct list_elem *list_next(struct list_elem *e);
void list_push_back(struct list *l, struct list_elem *e);
struct list_elem *list_remove(struct list_elem *e);
int list_empty(struct list *l);
size_t list_size(struct list *l);
void list_sort(struct list *l, list_less_func *less);
#endif
