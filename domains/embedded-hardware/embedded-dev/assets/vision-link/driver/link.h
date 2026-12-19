#pragma once
#include <stdint.h>
typedef struct {
    uint32_t last;
    uint8_t bytes[6], used;
} Link;
int receive(Link *state, uint8_t b);
