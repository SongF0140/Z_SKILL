#pragma once
#include <stdint.h>
/* CRC-8/SMBUS: poly 07, init 00, no reflection or final xor. */
static inline uint8_t crc8(const uint8_t *buf, unsigned len) {
    uint8_t c = 0;
    while (len--) {
        c ^= *buf++;
        for (unsigned i = 0; i < 8; ++i)
            c = (uint8_t)((c << 1) ^ ((c & 128) ? 7 : 0));
    }
    return c;
}
