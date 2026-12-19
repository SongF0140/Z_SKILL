#include <stdio.h>
#include "service/vision.h"
extern uint32_t now_ms, replies;
extern uint8_t sequence, decision;
int main(void) {
    Vision state={0};
    unsigned gap,b;
    while (scanf("%u %x",&gap,&b)==2) {
        if (b>255) return 2;
        now_ms+=gap;
        uint32_t prev=replies;
        feed(&state,(uint8_t)b);
        if (replies!=prev) printf("ACK %u %u\n",(unsigned)sequence,(unsigned)decision);
    }
    return 0;
}
