CC      := arm-none-eabi-gcc
OBJCOPY := arm-none-eabi-objcopy
CFLAGS  := -mcpu=arm7tdmi -mthumb -O2 -Wall -Wextra -ffreestanding -fno-builtin -std=c11

SRCS := farm_crops.c player_stamina.c economy_shipping.c
OBJS := $(SRCS:.c=.o)

.PHONY: all clean

all: $(OBJS)
	@echo "[+] Compiled all pure-C GBA mod modules successfully."

%.o: %.c fomt_gba.h
	$(CC) $(CFLAGS) -c $< -o $@

clean:
	rm -f $(OBJS) *.bin
