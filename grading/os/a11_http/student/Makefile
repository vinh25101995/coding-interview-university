CC      ?= gcc
CFLAGS  ?= -std=c11 -O2 -g -Wall -Wextra -Werror -D_GNU_SOURCE -pthread

httpserver: $(wildcard *.c) $(wildcard *.h)
	$(CC) $(CFLAGS) -o $@ $(wildcard *.c)

clean:
	rm -f httpserver
