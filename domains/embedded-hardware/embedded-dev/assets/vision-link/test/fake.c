#include "bsp/port.h"
uint32_t now_ms, replies;
uint8_t sequence, decision;
uint32_t tick_ms(void) { return now_ms; }
void write_ack(uint8_t seq, uint8_t accepted) {
    replies++;
    sequence = seq;
    decision = accepted;
}
