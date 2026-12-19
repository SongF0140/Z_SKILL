/* Reference target only. No GPIO, motor, UART or flash writes. */
#include "bsp/port.h"
static volatile uint32_t ticks;
volatile uint32_t mailbox;
uint32_t tick_ms(void) { return ticks++; }
void write_ack(uint8_t seq, uint8_t accepted) {
    mailbox = 0xAC000000u | ((uint32_t)seq << 8) | accepted;
}
