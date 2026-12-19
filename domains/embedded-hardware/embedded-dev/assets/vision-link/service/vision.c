#include "service/vision.h"
#include "config/settings.h"
#include "bsp/port.h"

void feed(Vision *s, uint8_t b) {
    int status = receive(&s->link, b);
    uint8_t *packet = s->link.bytes;
    if (status < 0 || (status == 1 && packet[4] > 100)) {
        s->rejected++;
    } else if (status == 1) {
        s->valid++;
        write_ack(packet[2], packet[4] >= MIN_SCORE);
    }
}
