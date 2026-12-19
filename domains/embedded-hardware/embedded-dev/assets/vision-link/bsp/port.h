#pragma once
#include <stdint.h>
uint32_t tick_ms(void);
void write_ack(uint8_t seq, uint8_t accepted);
