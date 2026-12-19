#include "common/crc.h"
#include "service/vision.h"
static Vision state;
extern unsigned _stack, _bss, _end;
void reset(void);
void parked(void) { for (;;) __asm volatile ("nop"); }
__attribute__((used,section(".vectors")))
const uintptr_t vectors[] = {(uintptr_t)&_stack, (uintptr_t)reset,
                            (uintptr_t)parked, (uintptr_t)parked};

void reset(void) {
    for (volatile unsigned *p=&_bss; p<&_end; ++p) *p=0;
    uint8_t packet[]={0xa5,0x5a,42,3,90,0};
    packet[5]=crc8(packet,5);
    for (unsigned i=0; i<6; ++i) feed(&state,packet[i]);
    parked();
}
