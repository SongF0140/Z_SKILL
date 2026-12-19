#include <stdio.h>
#include <assert.h>
#include "common/crc.h"
#include "service/vision.h"

extern uint32_t now_ms, replies;
extern uint8_t sequence, decision;
static Vision state;

static void push(uint8_t *packet, unsigned n) {
    for (unsigned i=0; i<n; i++) feed(&state,packet[i]);
}

int main(void) {
    assert(crc8((const uint8_t *)"123456789", 9)==0xf4);
    uint8_t msg[]={0xa5,0x5a,42,3,70,0};
    msg[5]=crc8(msg,5);
    feed(&state,0xff);
    feed(&state,0xa5);
    push(msg,3);
    assert(!replies);
    now_ms=49;
    push(msg+3,3);
    assert(replies==1 && sequence==42 && decision==1);
    msg[5]^=1;
    push(msg,6);
    assert(state.rejected==1 && replies==1);
    msg[4]=101;
    msg[5]=crc8(msg,5);
    push(msg,6);
    assert(state.rejected==2 && replies==1);
    msg[4]=69;
    msg[5]=crc8(msg,5);
    now_ms=UINT32_MAX-15;
    push(msg,3);
    now_ms=34;
    push(msg+3,3);
    assert(replies==1);
    push(msg,5);
    push(msg,6);
    assert(state.rejected==3 && replies==2 && decision==0);
    push(msg,6);
    assert(replies==3 && state.valid==3);
    for(unsigned i=0;i<256;i++) {
        msg[2]=(uint8_t)i;
        msg[5]=crc8(msg,5);
        push(msg,6);
        assert(sequence==i && replies==4+i);
    }
    puts("PASS: CRC, noise, split, threshold, corruption, range, timeout/wrap, resync, adjacent, 256 sequences");
    return 0;
}
