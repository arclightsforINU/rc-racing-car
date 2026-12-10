#include "Arduino.h"
#include "wheel_link.h"
#include "status_frame.h"
#include <stdio.h>
#include <stdlib.h>
SerialMock Serial;
static int fails = 0;
#define CHECK(c) do { if (!(c)) { printf("FAIL line %d: %s\n", __LINE__, #c); fails++; } } while (0)
static void frame(uint16_t st, uint16_t br, uint16_t ac, uint16_t bt, uint16_t dp) {
  uint8_t f[14] = {0xAA,0x55};
  uint16_t v[5] = {st,br,ac,bt,dp};
  for (int i=0;i<5;i++){ f[2+2*i]=v[i]&255; f[3+2*i]=v[i]>>8; }
  f[12]=0x55; f[13]=0xAA;
  for (int i=0;i<14;i++) Serial.rx.push_back(f[i]);
}
// Cue frame: AA 56 | cue (low nibble) + seq (high nibble) | 8 name bytes | check | 55 AA.
// `check` of -1 means the correct XOR; `name` is copied as given and padded with 0x00.
static void cueFrame(uint8_t cue, uint8_t seq, const char* name = "", int check = -1) {
  uint8_t f[14] = {0xAA, 0x56, (uint8_t)(cue | seq << 4), 0,0,0,0,0,0,0,0, 0, 0x55, 0xAA};
  for (int i = 0; i < 8 && name[i]; i++) f[3 + i] = name[i];
  uint8_t x = 0; for (int i = 2; i <= 10; i++) x ^= f[i];
  f[11] = check < 0 ? x : (uint8_t)check;
  for (int i = 0; i < 14; i++) Serial.rx.push_back(f[i]);
}
// A cue frame with raw bytes 3..10 (name field) and a correct check.
static void cueFrameRaw(uint8_t cue, uint8_t seq, const uint8_t* nameBytes) {
  uint8_t f[14] = {0xAA, 0x56, (uint8_t)(cue | seq << 4), 0,0,0,0,0,0,0,0, 0, 0x55, 0xAA};
  memcpy(f + 3, nameBytes, 8);
  uint8_t x = 0; for (int i = 2; i <= 10; i++) x ^= f[i];
  f[11] = x;
  for (int i = 0; i < 14; i++) Serial.rx.push_back(f[i]);
}
// Test frame: AA 57 | part | level | 7 filler bytes | check | 55 AA. `check` of -1 means the correct XOR;
// `filler` is the value of filler byte 4.
static void testFrame(uint8_t part, uint8_t level, int check = -1, uint8_t filler = 0) {
  uint8_t f[14] = {0xAA, 0x57, part, level, filler, 0,0,0,0,0,0, 0, 0x55, 0xAA};
  uint8_t x = 0; for (int i = 2; i <= 10; i++) x ^= f[i];
  f[11] = check < 0 ? x : (uint8_t)check;
  for (int i = 0; i < 14; i++) Serial.rx.push_back(f[i]);
}
static int takeCue(WheelLink& l) { return l.takeCue().cue; }
int main() {
  WheelLink l; 
  CHECK(!l.alive());
  Serial.rx.push_back(0x12); Serial.rx.push_back(0xAA); // garbage incl. stray AA
  frame(40000, 100, 65535, 1u<<12 /*button 13*/, 0xFFFF);
  l.poll(1000);
  CHECK(l.alive());
  CHECK(l.controls().steer == 40000 && l.controls().brake == 100 && l.controls().accel == 65535);
  CHECK(l.takePressed() == 0);            // held at link-up counts as already held
  frame(32768,0,0, 0, 0xFFFF); l.poll(1020);
  CHECK(l.takePressed() == 0);
  frame(32768,0,0, 1u<<12, 0xFFFF); l.poll(1040);
  CHECK(l.takePressed() == BTN_IGNITION);
  CHECK(l.takePressed() == 0);
  frame(32768,0,0, 0x3, 27000); l.poll(1060);     // paddles 1 and 2, dpad left
  CHECK(l.takePressed() == (BTN_PADDLE_DOWN|BTN_PADDLE_UP|DPAD_LEFT));
  frame(32768,0,0, 0, 0); l.poll(1080);
  CHECK((l.controls().held & DPAD_UP) && l.takePressed() == DPAD_UP);
  frame(32768,0,0, 0, 9000); l.poll(1100);
  CHECK(l.takePressed() == DPAD_RIGHT);
  frame(32768,0,0, 0, 4500); l.poll(1120);   // diagonal ignored
  CHECK(l.controls().held == 0);
  // a bad end marker followed immediately by a good frame must not lose the good frame
  frame(1,2,3,0,0xFFFF); Serial.rx[12] = 0x00;
  frame(7,8,9,0,0xFFFF); l.poll(1140);
  CHECK(l.controls().steer == 7);
  // loss
  l.poll(1140 + 301);
  CHECK(!l.alive() && l.controls().steer == 32768 && l.controls().accel == 0);
  // implausible frames are dropped: dpad above 35999 (not 0xFFFF), button bit above 13
  { WheelLink m;
    frame(100,0,65535, 1u<<12, 40000); m.poll(5000);
    CHECK(!m.alive());
    frame(100,0,65535, 1u<<13, 0xFFFF); m.poll(5010);
    CHECK(!m.alive());
    frame(100,0,65535, 0x1FFF, 35999); m.poll(5020);          // all real buttons, largest dpad angle
    CHECK(m.alive() && m.controls().accel == 65535);
  }
  // cue frame
  { WheelLink c;
    CHECK(takeCue(c) == CUE_NONE);
    cueFrame(CUE_WELCOME, 7, "Ann"); c.poll(100);
    { CueEvent e = c.takeCue(); CHECK(e.cue == CUE_WELCOME && strcmp(e.name, "Ann") == 0); }
    CHECK(takeCue(c) == CUE_NONE);                          // taken once
    cueFrame(CUE_DENIED, 8); c.poll(110);                   // empty name
    { CueEvent e = c.takeCue(); CHECK(e.cue == CUE_DENIED && e.name[0] == 0); }
    cueFrame(CUE_LOCKED, 9, "", 0x00); c.poll(120);         // bad check
    CHECK(takeCue(c) == CUE_NONE);
    cueFrame(CUE_LOCKED, 9); c.poll(130);                   // a bad frame did not use up its seq
    CHECK(takeCue(c) == CUE_LOCKED);
    cueFrame(CUE_NONE, 10); c.poll(140);                    // never sent
    cueFrame(CUE_COUNT, 11); c.poll(150);                   // unknown
    cueFrame(0x0F, 12); c.poll(160);
    CHECK(takeCue(c) == CUE_NONE);
    cueFrame(CUE_GOODBYE, 10, "Bob"); c.poll(170);          // an ignored frame did not use up its seq either
    CHECK(takeCue(c) == CUE_GOODBYE);
    cueFrame(CUE_GREET, 15, "Eve"); c.poll(180);
    { CueEvent e = c.takeCue(); CHECK(e.cue == CUE_GREET && strcmp(e.name, "Eve") == 0); }
    cueFrame(CUE_DENIED, 0); c.poll(190);                   // seq wraps 15 -> 0
    CHECK(takeCue(c) == CUE_DENIED);
    CHECK(!c.alive());                                      // cue frames never bring the link up
  }
  // the seq is the high nibble: bits that only differ there make a new cue, and the cue is the low nibble
  { WheelLink c;
    cueFrame(CUE_WELCOME, 3); c.poll(10); CHECK(takeCue(c) == CUE_WELCOME);
    cueFrame(CUE_WELCOME, 4); c.poll(20); CHECK(takeCue(c) == CUE_WELCOME);   // same cue, next seq
    cueFrame(CUE_GREET, 4); c.poll(30);   CHECK(takeCue(c) == CUE_NONE);      // same seq, other cue: duplicate
  }
  // name: 8 characters fill the field; printable ASCII 0x20..0x7E only; 0x00 pads and ends it
  { WheelLink c;
    cueFrame(CUE_WELCOME, 0, "ABCDEFGH"); c.poll(10);
    { CueEvent e = c.takeCue(); CHECK(e.cue == CUE_WELCOME && strcmp(e.name, "ABCDEFGH") == 0); }
    cueFrame(CUE_WELCOME, 1, " ~ x"); c.poll(20);
    { CueEvent e = c.takeCue(); CHECK(strcmp(e.name, " ~ x") == 0); }   // 0x20 and 0x7E are allowed
    uint8_t bad[4][8] = {{'A','B',0x1F,0,0,0,0,0}, {'A',0x7F,0,0,0,0,0,0}, {'A',0x80,0,0,0,0,0,0}, {0,0,0,0,0,0,0,0xC3}};
    for (int i = 0; i < 4; i++) { cueFrameRaw(CUE_WELCOME, 2 + i, bad[i]); c.poll(30 + i); CHECK(takeCue(c) == CUE_NONE); }
    cueFrame(CUE_WELCOME, 2, "OK"); c.poll(40);              // the refused frames did not use up seq 2
    { CueEvent e = c.takeCue(); CHECK(e.cue == CUE_WELCOME && strcmp(e.name, "OK") == 0); }
    // a later cue's name does not keep the tail of an earlier longer one
    cueFrame(CUE_WELCOME, 5, "LONGNAME"); cueFrame(CUE_WELCOME, 6, "Al"); c.poll(50);   // the first one is never taken
    { CueEvent e = c.takeCue(); CHECK(e.cue == CUE_WELCOME && strcmp(e.name, "Al") == 0); }
    // the name ends at the first 0x00; what follows is not part of it
    const uint8_t gap[8] = {'A', 0, 'B', 0, 0, 0, 0, 0};
    cueFrameRaw(CUE_WELCOME, 7, gap); c.poll(60);
    { CueEvent e = c.takeCue(); CHECK(e.cue == CUE_WELCOME && strcmp(e.name, "A") == 0); }
  }
  // three repeats play once; the laptop sends them between control frames
  { WheelLink c;
    frame(32768,0,0,0,0xFFFF); c.poll(1000);
    cueFrame(CUE_WELCOME, 4, "Ann"); frame(32768,0,0,0,0xFFFF); cueFrame(CUE_WELCOME, 4, "Ann");
    frame(32768,0,0,0,0xFFFF); cueFrame(CUE_WELCOME, 4, "Ann");
    c.poll(1060);
    CHECK(c.alive() && takeCue(c) == CUE_WELCOME && takeCue(c) == CUE_NONE);
    cueFrame(CUE_WELCOME, 4, "Ann"); c.poll(1080);          // late duplicate
    CHECK(takeCue(c) == CUE_NONE);
    cueFrame(CUE_DENIED, 5); c.poll(1100);
    CHECK(takeCue(c) == CUE_DENIED);
    // first copy lost: the second still plays
    cueFrame(CUE_GOODBYE, 6, "", 0x55); cueFrame(CUE_GOODBYE, 6); c.poll(1120);
    CHECK(takeCue(c) == CUE_GOODBYE);
    // garbage around and inside the stream, and a control frame right after a cue
    Serial.rx.push_back(0xAA); Serial.rx.push_back(0x56); Serial.rx.push_back(0x01);
    cueFrame(CUE_DENIED, 7); frame(5,0,0,0,0xFFFF); Serial.rx.push_back(0x55); c.poll(1140);
    CHECK(takeCue(c) == CUE_DENIED && c.controls().steer == 5);
    // a cue frame does not disturb button edges
    frame(32768,0,0,1u<<2,0xFFFF); cueFrame(CUE_LOCKED, 8); c.poll(1160);
    CHECK(takeCue(c) == CUE_LOCKED && c.takePressed() == BTN_HEADLIGHT);
  }
  // cue frames do not keep the link alive: only control frames do
  { WheelLink c;
    frame(32768,0,0,0,0xFFFF); c.poll(2000);
    CHECK(c.alive());
    cueFrame(CUE_WELCOME, 1); c.poll(2200);
    CHECK(c.alive() && takeCue(c) == CUE_WELCOME);
    cueFrame(CUE_DENIED, 2); c.poll(2301);                  // 301 ms after the last control frame
    CHECK(!c.alive());
    CHECK(takeCue(c) == CUE_DENIED);                        // still delivered; the car drops it while the link is down
    WheelLink d;
    cueFrame(CUE_WELCOME, 1); d.poll(10); cueFrame(CUE_DENIED, 2); d.poll(20);
    CHECK(!d.alive());
  }
  // the first cue after boot plays even with seq 0; so does the first one after a link drop
  { WheelLink c;
    cueFrame(CUE_GOODBYE, 0); c.poll(500);
    CHECK(takeCue(c) == CUE_GOODBYE);
    cueFrame(CUE_GOODBYE, 0); c.poll(510);
    CHECK(takeCue(c) == CUE_NONE);
    frame(32768,0,0,0,0xFFFF); c.poll(520);
    cueFrame(CUE_WELCOME, 9); c.poll(530);
    CHECK(takeCue(c) == CUE_WELCOME);
    c.poll(530 + 301);                                      // link drops: the laptop program may have restarted
    CHECK(!c.alive());
    cueFrame(CUE_WELCOME, 9); c.poll(900);                  // same seq as before the drop
    CHECK(takeCue(c) == CUE_WELCOME);
  }
  // test frame: the circuit check's command, valid for LINK_TIMEOUT_MS after the latest frame
  { WheelLink c;
    CHECK(!c.testCommand().active);
    frame(32768,0,0,0,0xFFFF); c.poll(1000);
    testFrame(TEST_HEADLIGHT, 80); c.poll(1010);
    CHECK(c.testCommand().active && c.testCommand().part == TEST_HEADLIGHT && c.testCommand().level == 80);
    testFrame(TEST_BUZZER, 100); c.poll(1020);
    CHECK(c.testCommand().part == TEST_BUZZER && c.testCommand().level == 100);   // the latest frame wins
    c.poll(1020 + 300);
    CHECK(c.testCommand().active);                          // 300 ms: still held
    c.poll(1020 + 301);
    CHECK(!c.testCommand().active);                         // 301 ms: test mode ends
    testFrame(TEST_NONE, 0); c.poll(1400);
    CHECK(c.testCommand().active && c.testCommand().part == TEST_NONE && c.testCommand().level == 0);
    for (int ms = 1410; ms < 3000; ms += 20) { testFrame(TEST_LCD, 1); frame(32768,0,0,0,0xFFFF); c.poll(ms); CHECK(c.alive() && c.testCommand().active); }
    for (int part = 0; part < TEST_PART_COUNT; part++) { testFrame(part, 100); c.poll(3000); CHECK(c.testCommand().part == part && c.testCommand().level == 100); }
  }
  // every part with a bad frame is ignored: check, part, level, filler
  { WheelLink c;
    testFrame(TEST_TAIL, 50, 0x55); c.poll(10);
    CHECK(!c.testCommand().active);
    testFrame(TEST_PART_COUNT, 50); c.poll(20);
    CHECK(!c.testCommand().active);
    testFrame(255, 50); c.poll(30);
    CHECK(!c.testCommand().active);
    testFrame(TEST_TAIL, 101); c.poll(40);
    CHECK(!c.testCommand().active);
    testFrame(TEST_TAIL, 50, -1, 1); c.poll(50);
    CHECK(!c.testCommand().active);
    testFrame(TEST_TAIL, 100); c.poll(60);
    CHECK(c.testCommand().active);
  }
  // test frames do not keep the link alive, are not mistaken for cues or button edges, and a
  // control frame next to them is still read
  { WheelLink c;
    frame(32768,0,0,0,0xFFFF); c.poll(2000);
    testFrame(TEST_TAIL, 50); c.poll(2200);
    CHECK(c.alive() && c.testCommand().active && takeCue(c) == CUE_NONE);
    testFrame(TEST_TAIL, 50); c.poll(2301);
    CHECK(!c.alive() && c.testCommand().active);
    WheelLink d;
    testFrame(TEST_TAIL, 50); d.poll(10);
    CHECK(!d.alive() && d.testCommand().active);
    WheelLink e;
    frame(32768,0,0,0,0xFFFF); e.poll(5);
    testFrame(TEST_TAIL, 50); frame(5,0,0,1u<<2,0xFFFF); testFrame(TEST_TAIL, 60); e.poll(10);
    CHECK(e.alive() && e.controls().steer == 5 && e.takePressed() == BTN_HEADLIGHT && e.testCommand().level == 60);
  }
  // status frame
  StatusReport r{}; r.gear = 4; r.bits = statusBit(ST_IGNITION,true)|statusBit(ST_TIME_STOP,true)|statusBit(ST_SENSOR_FAULT,true);
  r.wiper=2; r.output=-30; r.steering=-100; r.face=5; r.speedCmPerS=0x0102; r.frontCm=DISTANCE_NONE; r.rearCm=0x0304; r.batteryMv=0; r.limit=LIMIT_POT; r.lightMode=2; r.runSeconds=0x0506; r.maxOutputPct=56;
  Serial.tx.clear();
  sendStatusFrame(r); sendStatusFrame(r);
  CHECK(Serial.tx.size()==48);
  uint8_t* f = Serial.tx.data();
  CHECK(f[0]==0xA5&&f[1]==0x5A&&f[22]==0x5A&&f[23]==0xA5);
  CHECK(f[2]==0 && f[24+2]==1 && f[3]==4);
  CHECK(f[4]==0x01 && f[5]==0xC0);          // bit0, bits 14+15
  CHECK(f[6]==(2|29<<2) && f[7]==(uint8_t)-30 && f[8]==(uint8_t)-100 && f[9]==5);
  CHECK(f[10]==0x02&&f[11]==0x01&&f[12]==0xFF&&f[13]==0xFF&&f[14]==0x04&&f[15]==0x03);
  CHECK(f[16]==0&&f[17]==0&&f[18]==0x38&&f[19]==0x06&&f[20]==0x05);
  uint8_t x=0; for(int i=2;i<=20;i++) x^=f[i]; CHECK(f[21]==x);
  { uint8_t y=0; for(int i=2;i<=20;i++) y^=f[24+i]; CHECK(f[24+21]==y); }
  Serial.room = 23; Serial.tx.clear(); sendStatusFrame(r); CHECK(Serial.tx.empty());
  Serial.room = 64; sendStatusFrame(r); CHECK(Serial.tx[2]==3);   // skipped frame left a gap
  // byte 18: limit in bits 0-3, headlight mode + 1 in bits 4-5, and the check covers it
  { Serial.room = 64; Serial.tx.clear(); StatusReport q = r; q.limit = LIMIT_THROTTLE_HELD; q.lightMode = 0;
    sendStatusFrame(r); sendStatusFrame(q);
    CHECK(Serial.tx[18]==0x38 && Serial.tx[24+18]==0x17);
    uint8_t a=0, b=0; for(int i=2;i<=20;i++) { a^=Serial.tx[i]; b^=Serial.tx[24+i]; }
    CHECK(Serial.tx[21]==a && Serial.tx[24+21]==b);
    CHECK((a^b) == (uint8_t)(Serial.tx[2]^Serial.tx[24+2]^0x38^0x17)); }   // the frames differ only in sequence and byte 18
  // byte 18 bits 6-7: which stage 2 parts are fitted; the check covers them
  { Serial.room = 64; Serial.tx.clear(); StatusReport q = r; q.limit = LIMIT_GEAR; q.lightMode = 1;
    StatusReport both = q, front = q, wheel = q; both.hasFrontSonar = both.hasWheelSpeed = true; front.hasFrontSonar = true; wheel.hasWheelSpeed = true;
    sendStatusFrame(q); sendStatusFrame(front); sendStatusFrame(wheel); sendStatusFrame(both);
    CHECK(Serial.tx[18] == 0x29 && Serial.tx[24+18] == 0x69 && Serial.tx[48+18] == 0xA9 && Serial.tx[72+18] == 0xE9);
    for (int n = 0; n < 4; n++) { uint8_t c = 0; for (int i = 2; i <= 20; i++) c ^= Serial.tx[24*n+i]; CHECK(Serial.tx[24*n+21] == c); } }
  printf(fails ? "FAILED\n" : "ok\n");
  return fails;
}
