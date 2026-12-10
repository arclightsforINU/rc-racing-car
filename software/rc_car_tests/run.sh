#!/bin/sh
# Host tests for software/rc_car, built against the small Arduino stand-ins in this folder (no board needed):
# control, cue, test and status frames, drive rules, circuit check, supply voltage, sign-in cues, ignition, lamps and horn, console lines, the ESC model, LCD address probing and I2C timeout, sonar fault, buzzer timing.
# Prints one result line per test; any FAIL or FAILED line is a failure.
set -e
T=$(cd "$(dirname "$0")" && pwd)
S=$T/../rc_car
B=$(mktemp -d)
trap 'rm -rf "$B"' EXIT
build() { c++ -std=c++11 -I"$T" -I"$S" -w "$@"; }
# A copy of the sketch with both stage 2 parts fitted.
P=$B/parts
cp -R "$S" "$P"
sed -i.bak 's/HAS_FRONT_SONAR = false/HAS_FRONT_SONAR = true/; s/HAS_WHEEL_SPEED = false/HAS_WHEEL_SPEED = true/' "$P/settings.h"

build "$S/wheel_link.cpp" "$S/status_frame.cpp" "$T/test.cpp" -o "$B/frames"
"$B/frames"
build "$S/drive.cpp" "$T/stubs.cpp" "$T/drive_test.cpp" -o "$B/drive"
"$B/drive" | tail -1
# review_test.cpp runs one scenario per process (drive.cpp keeps file-level state).
build "$S/drive.cpp" "$T/stubs.cpp" "$T/review_test.cpp" -o "$B/review"
for t in brake_after_touch brake_after_real_run short_blip_not_forward reverse_after_brake reverse_after_coast reverse_tap \
         shift_to_p_under_brake no_shift_to_p_without_brake light_brake_unseen brake_tick forward_not_sure \
         limit_link_lost limit_arming limit_ignition_off limit_park limit_gear limit_pot limit_rear_stop limit_time_stop \
         limit_throttle_held test_esc_forward_clamped test_esc_ramps test_esc_waits_for_arming test_esc_needs_link \
         test_other_parts_leave_the_esc_neutral test_ending_cuts_the_esc test_steer front_not_fitted; do
  "$B/review" "$t" | tail -1
done
c++ -std=c++11 -I"$T" -I"$P" -w "$P/drive.cpp" "$T/stubs.cpp" "$T/review_test.cpp" -o "$B/review_parts"
for t in front_cap_follows_the_distance front_brake_once_when_closing_in front_no_brake_without_a_forward_run \
         front_no_brake_when_not_closing_in front_fault_caps_at_first_gear front_ignored_in_reverse; do
  "$B/review_parts" "$t" | tail -1
done
build "$S/face.cpp" "$T/face_test.cpp" -o "$B/face"
for address in 39 63 0; do "$B/face" "$address" | tail -1; done
# I2C timeout: the LCD goes off for good, at boot probing or mid-update.
"$B/face" 39 flag_after_writes 3 | tail -1
"$B/face" 39 flag_on_probe | tail -1
# LCD unplugged after boot: silent after LCD_PROBE_MISSES probes, redrawn when it answers again; no scan when a bus stall
"$B/face" 39 unplug | tail -1
"$B/face" 39 unplug_short | tail -1
# No backpack at the listed addresses: one scan names the other device on the bus, if any
for stray in 0 8 32 119; do "$B/face" 0 scan $stray | tail -1; done
"$B/face" 0 flag_on_probe | tail -1
# Rear sonar: silent echo line = miss, rising echo = alive.
build "$S/sonar.cpp" "$T/sonar_test.cpp" -o "$B/sonar"
"$B/sonar" | tail -1
# Sign-in cues on the car's outputs (melodies and their priority against the car's own beeps, LCD message,
# face byte, welcome lights), one scenario per process.
build "$S/accessories.cpp" "$S/melody.cpp" "$T/buzzer_stub.cpp" "$S/face.cpp" "$T/cue_test.cpp" -o "$B/cue"
for t in welcome denied locked goodbye greet late_tick silent_without_cue dropped_in_reverse dropped_when_link_lost \
         cut_by_reverse cut_by_link_lost cut_after_last_note_started no_notone_when_silent plays_after_beeping_ends \
         replaced same_cue_again_restarts \
         message_table message_timeout message_is_incremental message_replaced message_priority message_cue_during_link_lost \
         lights_welcome lights_greet lights_not_for_other_cues lights_after_the_end_stay_dark lights_restart_on_new_cue \
         lights_headlights_on \
         blocked_ignition blocked_gear blocked_brake blocked_hazard blocked_steer blocked_lane blocked_link \
         ended_ignition ended_gear ended_brake ended_hazard ended_steer ended_lane ended_link; do
  r=$("$B/cue" "$t") || r="cue $t: FAILED or crashed"  # a crash prints nothing
  echo "$r" | tail -1
done
# Ignition melodies, lamp check, READY, headlamp escort, emergency stop signal, horn priority and the lock blink,
# one scenario per process.
build "$S/accessories.cpp" "$S/melody.cpp" "$T/buzzer_stub.cpp" "$S/face.cpp" "$T/vehicle_test.cpp" -o "$B/vehicle"
for t in ignition_on_melody ignition_off_melody ignition_melody_dropped_when_link_lost \
         ignition_melody_dropped_under_horn ignition_melody_replaces_cue_melody lamp_check_mode_off \
         lamp_check_mode_on lamp_check_mode_auto_dark lamp_check_mode_auto_bright lamp_check_high_beam \
         lamp_check_not_reported lamp_check_ends_with_ignition ready_message \
         ready_reports_a_face_number_below_message ready_replaced_by_sign_in_message \
         ready_not_without_ignition headlights_need_ignition high_beam_with_ignition escort_expiry \
         escort_after_auto_dark escort_after_high_beam escort_not_when_dark escort_ends_on_ignition \
         escort_ends_on_headlight_button escort_restarts_with_next_ignition_off ess_engages_when_stopped \
         ess_threshold_is_the_flash_threshold ess_not_for_a_brake_from_rest \
         ess_needs_the_brake_held_until_the_stop ess_not_when_hazards_already_on ess_not_when_hazards_on_for_another_reason ess_ends_on_accelerating \
         ess_ends_on_hazard_button ess_again_after_moving ess_blinks_the_turn_lamps horn_steady_while_held \
         horn_wins_over_reverse_beep link_lost_wins_over_horn link_lost_beeps_even_with_a_horn_bit \
         horn_cuts_a_melody melody_on_the_tick_the_horn_ends horn_with_ignition_off_and_in_gear \
         goodbye_blinks_once_when_parked goodbye_blinks_with_ignition_on goodbye_not_in_gear \
         goodbye_ends_when_leaving_p brake_light_with_the_emergency_brake; do
  r=$("$B/vehicle" "$t") || r="vehicle $t: FAILED or crashed"
  echo "$r" | tail -1
done
# Circuit check: acceptance and refusal rules, sense readings, and every output while it runs, one scenario per process.
build "$S/accessories.cpp" "$S/melody.cpp" "$T/buzzer_stub.cpp" "$S/face.cpp" "$S/circuit_check.cpp" "$T/circuit_test.cpp" -o "$B/circuit"
for t in accepted_when_parked_and_linked refused_ignition refused_gear refused_gear_reverse refused_link \
         refused_reason_order refusal_ends_with_the_frames ends_when_a_condition_fails \
         ends_when_the_frames_stop sense_readings sense_pulses_count_from_each_start only_the_commanded_part \
         buzzer_is_one_steady_tone horn_and_melodies_are_silent the_lcd_shows_its_pattern \
         normal_control_returns headlights_follow_the_level wiper_follows_the_level; do
  r=$("$B/circuit" "$t") || r="circuit $t: FAILED or crashed"
  echo "$r" | tail -1
done
# Buzzer: steady tones only, each timed sound ended by service(), one scenario per process.
build "$S/buzzer.cpp" "$S/melody.cpp" "$T/buzzer_test.cpp" -o "$B/buzzer"
for t in gapless_melody timed_sound_ends steady_sound_lasts replacement_sets_the_end late_service; do
  r=$("$B/buzzer" "$t") || r="buzzer $t: FAILED or crashed"
  echo "$r" | tail -1
done
# Logic supply: bandgap measurement with its settling time, once per period.
build "$S/supply.cpp" "$T/supply_test.cpp" -o "$B/supply"
"$B/supply" | tail -1
# Console lines, once with the settings as they are and once with both stage 2 parts fitted.
build "$S/console.cpp" "$T/console_test.cpp" -o "$B/console"
r=$("$B/console") || r="console: FAILED or crashed"
echo "$r" | tail -1
c++ -std=c++11 -I"$T" -I"$P" -w "$P/console.cpp" "$T/console_test.cpp" -o "$B/console_parts"
r=$("$B/console_parts") || r="console (parts fitted): FAILED or crashed"
echo "$r" | tail -1
