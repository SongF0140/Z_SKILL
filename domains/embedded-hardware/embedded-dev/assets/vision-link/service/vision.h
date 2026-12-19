#pragma once
#include "driver/link.h"
typedef struct {
    Link link;
    uint32_t valid, rejected;
} Vision;
void feed(Vision *state, uint8_t byte);
