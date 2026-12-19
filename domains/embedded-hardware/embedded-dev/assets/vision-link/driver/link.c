#include "driver/link.h"
#include "config/settings.h"
#include "common/crc.h"
#include "bsp/port.h"

int receive(Link *s, uint8_t b) {
    uint32_t now = tick_ms();
    if (s->used && now - s->last >= GAP_MS) s->used = 0;
    s->last = now;
    if (s->used == 0 && b != 0xA5) return 0;
    if (s->used == 1 && b != 0x5A) {
        s->used = (b == 0xA5);
        return 0;
    }
    s->bytes[s->used++] = b;
    if (s->used < sizeof s->bytes) return 0;
    s->used = 0;
    if (crc8(s->bytes, 5) == b) return 1;
    /* Keep a possible new prefix after a missing or corrupted byte. */
    for (unsigned i = 1; i < 6; ++i) {
        if (s->bytes[i] == 0xA5 && (i == 5 || s->bytes[i+1] == 0x5A)) {
            for (; i < 6; ++i) s->bytes[s->used++] = s->bytes[i];
            break;
        }
    }
    return -1;
}
