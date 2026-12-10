#include "melody.h"

#include "buzzer.h"
#include "settings.h"

namespace {

using namespace melody;

struct Melody {
  const Note* notes;
  uint8_t count;
};

template <uint8_t N>
constexpr Melody melodyOf(const Note (&notes)[N]) { return {notes, N}; }

const Melody MELODIES[TUNE_COUNT] = {
    /* none         */ {nullptr, 0},
    /* welcome      */ melodyOf(MELODY_WELCOME),
    /* denied       */ melodyOf(MELODY_DENIED),
    /* locked       */ melodyOf(MELODY_LOCKED),
    /* goodbye      */ melodyOf(MELODY_GOODBYE),
    /* greet        */ melodyOf(MELODY_GREET),
    /* ignition on  */ melodyOf(MELODY_IGNITION_ON),
    /* ignition off */ melodyOf(MELODY_IGNITION_OFF),
};

Melody playing = {nullptr, 0};  // notes == nullptr: silent
uint8_t nextNote = 0;
uint32_t nextNoteMs = 0;  // scheduled start of the next note, so late ticks do not add up

// The last note is still sounding until nextNoteMs, so the melody ends then.
void advance(uint32_t now) {
  if (playing.notes == nullptr || static_cast<int32_t>(now - nextNoteMs) < 0) return;
  if (nextNote == playing.count) {
    playing = MELODIES[TUNE_NONE];
    return;
  }
  const Note& n = playing.notes[nextNote++];
  nextNoteMs += n.ms;
  if (n.hz > 0) buzzer::play(n.hz, n.ms, now);
}

void stop() {
  if (playing.notes == nullptr) return;
  buzzer::stop();
  playing = MELODIES[TUNE_NONE];
}

void start(Tune tune, uint32_t now) {
  stop();
  playing = MELODIES[tune];
  nextNote = 0;
  nextNoteMs = now;
}

}  // namespace

namespace melody {

void update(Tune tune, bool allowed, uint32_t now) {
  if (!allowed) return stop();
  if (tune != TUNE_NONE) start(tune, now);
  advance(now);
}

}  // namespace melody
