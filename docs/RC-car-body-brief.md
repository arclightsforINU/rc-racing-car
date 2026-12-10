# RC car: brief for the body/chassis designer

Reference data for whoever designs the body (cover) and mounts of the RC car. It covers the car, the electronics that must fit under or on the body, their sizes and positions, and the open requests from the electronics side. Values are tagged:

- **[measured]**: taken from the real part, a manufacturer spec or a delivered model file
- **[estimate]**: read from photos or derived; measure before relying on it
- **[decided]**: a design decision of the electronics side; ask before changing

Dates are 2026.

## Cover v5 check (2026-12-05)

The final body is cover v5 (`inputs/cover_v5`): a 3 mm acrylic frame (faces FP and RP, ribs R1-R8, side panels PL1/PL2/PR1/PR2, spines SL1/SL2/SR1/SR2), kerf-bent 3 mm MDF skins K1-K9 and a 2 mm acrylic LCD window cover LCDW. It was placed from its own joints, with the wheel arches concentric with the axles (G 72 and 336): bottom edge H 27.18, side panels at Y +/-85.25, FP inner face G -21.0, RP inner face G 398.0. This section overrides the older lines below that describe the v2 body (they point here). Frame as in section 2; the electronics side checked each item against that placement.

- **Rear lamps.** The two outer RP holes (Y -85, +86) sit exactly over RP's leg slots, so the side panels PL2/PR2 are directly behind them and an LED cannot go in. Mapping: turn signals (yellow) in the holes at Y -74 and +75 (H 83.2), brake lamps (red) in two NEW holes at Y +/-63.5, H 83.2, reverse lamp (white) in the hole at Y -59.5, H 52.2. Front lamps keep their holes (H 86.6).
- **Requests, body not cut yet:** in RP.svg move the two outer holes to Y +/-63.5 at the same height; cut K5R with its optional (blue) layer on (the wiper wire slot, 10 x 5). **Already cut:** drill two 5 mm holes at Y +/-63.5, same height (acrylic 3 mm: small bit first, slow, or melt with a hot nail); cut a 10 x 5 slot in K5R by hand at G 126.6, Y -28.9.
- **Wiper.** The SG90 sits on the outside of the windscreen next to that slot and wipes the LCDW cover; its wire goes in through the slot. It cannot go inside under the window: the front spines come down to H 132 beside the LCD and ribs R4/R5 leave only 3-4 mm in front of and behind it.
- **Light sensor.** Hole 6 mm in K6R at G 242.5, Y 0.4 (inner surface H 163.9). The CdS stands on a stand on the deck plate directly under it, its face about 2 mm under the skin; nothing of the body is lower than H 163.6 over the stand.
- **Fixing (decided by the team: both).** The car's existing body posts with clips through holes drilled in the skin where the posts come up, and/or double-sided tape or hook-and-loop pads; the spots are decided on the car. The fixing must hold the bottom edge at about 34 mm, with the arch centres about 7 mm above the axles: the rear sonar holder stands on a 3 mm shelf behind the plate and needs that height under the roof spines.
- **Clearances.** Rear sonar holder (51 x 15 x 34, on its shelf at H 89-123): its top is 2.2 mm under spines SL2/SR2 (lowest H 125.2); a lower body hits it. Its transducers poke about 6 mm out of RP's opening, which is open to the bottom edge, so the body lowers on over them. The jumper housings on the sonar's pins are 6.7 mm under K9: bend their wires forward before fitting. Jumpers #1 (a1), #14 (j1), #15 (j2) are 12.1 mm under rib R7. Front wheels clear the arches at full steering if the steering axis is at the wheel's centre (3.3 mm at 25 deg); about 10 mm inboard they touch near 25 deg, so turn the wheel to both stops with the body on. The rear opening (Y -41.5..42.5, up to H 134.2) clears the rear sonar beam and the USB cable, which leaves under the rear strip.
- **Length.** The body is longer than the car: FP is about 22 mm ahead of the car's front end (G 0), RP about 30 mm behind the rear (G 370), the top spines reach G 417. From the breadboard to the front face is about 40 cm, so the front lamp wires need 2 jumpers joined, 3 if short.
- **LCD.** Under the window, centred at G 156.7, glass face at H 146, riser top H 126 (about 40 above the plate), between R4 (G 110.6-113.6) and R5 (G 201-204) with 2-5 mm to spare; its pin housings pass under R5 (lowest edge H 158.9 over |Y| < 30).
- **GND rail strips** are used whole (the team has no saw): one 165 x 9 x 8.5 strip per face, centred, nearly filling the 167.5 between the side panels. Front: H 73-82, under the lamps; it covers the top 4 mm of the stage 2 sonar holes and the bottom 2 mm of the camera hole from inside, so for the stage 2 front parts the strip moves down to H 51-60, under the sonar holes (clear of every panel), and each front LED's short leg reaches it through a female jumper; the board side stays as it is. Above the lamps it cannot go: R1 is 6.6 behind FP. Rear: H 69-78, across the opening below the sonar (transducers about H 98-114), taped on the 40 mm each side of the opening. The reverse lamp's short leg reaches the strip through a female jumper. Without the body the same strips are taped across the bumpers.
- **Not modelled.** The free corner flaps of some skins (ends of K1, K2, K4, K9 and the lower ends of K5/K6) are left out of the data: their shape is not fixed by the frame.

## 1. Project frame

- Evaluation: Wed 2026-12-09.
- Stage 1 (the evaluation build): Arduino UNO R3 kit parts only (LK Embedded Uno R3 Advanced Kit), powered and driven by a laptop over a USB cable. Stage 2 adds ordered parts (Bluetooth, battery pack, camera, front sonar) only if they arrive in time. Mounts for stage 2 parts are welcome but must not block stage 1.
- Constraints: no soldering iron and no multimeter (jumpers, breadboard and plugs only); no driving tests on the car (a wheels-up check is possible).
- The body is now a laser-cut 3 mm MDF design (guide: `채움_설계_가이드.pdf`, "RC카 커버 채움형 조립 설계" v2, one 900 x 600 sheet, 25 parts). It replaces the earlier 3D-printed cover. The original car model is licensed CC BY-NC-ND: team use only, no public sharing. Final body: cover v5, see "Cover v5 check" above (the v2 guide describes an earlier version).

## 2. Coordinates

All positions in this file use one frame:

- **G**: mm rearward from the body's front tip (nose). The laser guide's positions ("mm from the front end") appear to use the same origin: its LCD window panel K5 (between ribs R4 at 162 and R5 at 250) matches the LCD position below. [estimate]
- **Y**: mm across the car from its centre line, positive to the left.
- **H**: mm above the ground.

## 3. Car

| Item | Value | Tag |
|---|---|---|
| Car overall (from phone scan) | about 370 long, 200 wide, 92 tall | estimate (scan error several mm) |
| Wheel diameter | 70 | measured |
| Usable length between front and rear wheels | 170 | measured, taken narrower on purpose |
| Front bumper zone (keep clear) | 50 ahead of the front axle | decided |
| Acrylic deck plate | 60 x 300, top at H about 86 (designer scan; team photo estimate 80-95). "Front" engraved at its front end | measured / estimate |
| Under the plate | LiPo battery and ESC; full | measured |
| Steering | stock servo; body rubs past about 15 deg of steering. Software limits steering to about +/-13 deg, but the full mechanical lock must still clear the body | measured / decided |
| Heat | ESC heatsink and motor: keep at least 10 mm gap and open air above the heatsink | decided |
| Mounting | only to existing screw points (shock-tower screws, existing body posts). No new holes in the car chassis | decided |

Scan file: `inputs/models/Scaniverse 2026-12-02 125118.stl` (metres, scale x1000; not watertight; reference shape only). Layout photo: `inputs/photos/chassis/KakaoTalk_Image_2026-12-02-16-21-11_003.png`. Hardware photos: `inputs/photos/car-hardware/`.

## 4. Fixed layout on the plate

| Item | Position | Size | Tag |
|---|---|---|---|
| UNO + kit proto shield + 170-point mini breadboard | rear of the plate, on brass standoffs; about G 255-330, centred | 68.6 x 53.4 footprint; stack top about 40-50 above the plate (H about 126-136) | position measured, height estimate |
| Free plate area | in front of the UNO, about 150 x 60 | | measured |
| Printed chassis base `RCchassis.stl` (if still used) | front part of the plate, G about 101.7-251.7 | 150 x 78 x 15. LCD posts 75 x 31 apart, 9.5-84.5 from its rear end; I2C cable cut-out; HC-06 pocket; ESP32-CAM pocket about 29 x 42 with the lens support at its front end; side wire channels and cable-tie slots | measured from the file |

The body's inside must clear the top of the UNO stack (jumper tips included) with the body on. Laser guide numbers: inner height above the body's bottom edge is about 81-89 at G 200-300, 71-82 at G 300-360, 55-62 from G 380. So at the UNO (G 255-330) the body's bottom edge must sit at least (UNO top - 71) above the ground, about 55-65 mm. Check on the car.

## 5. Parts that touch the body

### Stage 1 (must work on 12-09)

| Part | Size | Where | Requirement | Tag |
|---|---|---|---|---|
| Front LEDs: headlights 2 (white), turn signals 2 (yellow) | 5 mm LEDs, rim 5.8 | front face | Laser guide FP: 4 x 5.0 holes, 24.5 above the bottom edge; inner pair +/-63.5 headlights, outer pair +/-74.5 turn. LED pushed in from inside, held by the rim | decided, matches |
| Rear LEDs: tail/brake 2 (red), turn signals 2 (yellow), reverse 1 (white) | 5 mm | rear face | Laser guide RP: 5 x 5.0 holes; outer pair +/-85 tail, inner pair +/-74 turn (height 37.5), top centre 1 reverse | decided, matches; **superseded: see "Cover v5 check"** |
| GND rail strips, 2 | power-rail strip peeled off the kit 830-point breadboard, about 165 x 9 x 8.5 (cut or use as needed) | inside the front face just below the LED holes; inside the rear face above the sonar notch, its lower edge on the notch's top line (a strip across the notch would sit in front of the transducers) | LED short legs (-) plug straight into it (the rear lamps' legs bend up); one wire from each strip to the UNO. Fixed with its own double-sided tape. If the reverse lamp hole overlaps the rear strip, about 10 mm of strip is cut out there | strip size estimate; **superseded: see "Cover v5 check"** |
| Buzzer (kit; if present) | about 12 mm diameter | rear, its - leg in the rear rail strip | Inside the body is fine; nothing needs to be open | estimate |
| Rear ultrasonic sensor HC-SR04 | board 45 x 20, two 16 mm transducers about 26 apart, 12 deep; on the kit clear acrylic holder 51 x 15 x 34 | on a 3 mm shelf taped on the plate and reaching about 39 mm past its rear end, centred, facing straight back, level; the holder's back is about G 406, so the transducers poke about 6 mm out of RP's opening. Transducer centre at plate top + 20 (H about 106) | Nothing inside a 15 deg cone from the transducers. If the body blocks it, the sensor reads about 5 cm, the car thinks something is behind it, and reverse is disabled. Laser guide RP: 71 x 44 notch open from the bottom edge. Check: transducers fully inside the notch seen from behind | measured / decided |
| 1602 LCD with I2C board | 80 x 36, about 20 deep with the I2C board; visible area about 71 x 24 | under the roof window, about G 164.7-244.7 (centre G 204.7), lying flat, face up | Readable from above. Laser guide K5: 72 x 30 window, 89 above the body's bottom edge. The LCD must be raised on a riser to just under the window (a riser of about 60 if the body sits at its original height). Its 4 pins and the blue contrast screw stay reachable with the body off. I2C wires 30 cm or less | decided; **superseded: see "Cover v5 check"** |
| Light sensor (CdS) | 5 mm head | on the mini breadboard on the UNO (about G 255-330, near centre), facing up | Must see daylight with the body on; it drives the automatic headlights. Under opaque MDF it always reads "dark". **Needs a hole of about 6 mm in the roof directly above it** | decided; hole requested; **superseded: see "Cover v5 check"** |
| Wiper servo SG90 (kit option 2; if present) | body 23 x 12.2, 32 across the tabs, about 29 tall with the horn; 3-wire lead about 25 cm | windscreen base | Must be visible to make sense. Options: mount on top of the windscreen roof panel with a 10 x 5 wire slot, or drop the wiper | open, team to decide; **superseded: see "Cover v5 check"** |
| USB cable to the UNO | USB-B plug | UNO USB port (rear) | Stage 1 runs on this cable (the kit's straight A-B). It bends down right behind the plug at the plate's end, through a notch in the sonar shelf, passes just in front of the rear rail strip and under it, and leaves through the lower part of RP's opening; tied to the chassis once | decided |

### Stage 2 (only if parts arrive)

| Part | Size | Where | Requirement | Tag |
|---|---|---|---|---|
| Front ultrasonic HC-SR04 | as above | front, facing straight ahead, level, at least 30 above ground | Laser guide FP: 2 x 16.4 holes, 26 apart, 17.5 above the bottom edge. Matches | decided |
| ESP32-CAM | 27 x 40.5, about 15 thick with the lens | front of the plate (chassis base pocket), lens facing forward | **Lens hole goes in the front face (FP), above the sonar holes, not in the roof.** The camera shows the driver's view on the laptop | decided |
| HC-06 Bluetooth | 37 x 16 x about 8 | near the UNO | Plug reachable (unplugged for uploads); not boxed in metal | decided |
| 6 x AA holder | 93 x 58 x 16, about 160 g with cells | low and central | DC plug reaches the UNO jack; cells changeable | decided |
| Power bank | 138 x 68 x 10, 115 g | under the plate or another flat spot | USB port reachable; removable | decided |
| TCRT5000 | 32 x 14 x about 12 | 2-10 from a wheel's inner face | | decided |
| BX100 LiPo alarm | 40 x 25 x 11 | on the battery balance lead | Display visible and beeper audible with the body on | decided |

## 6. Wires between the UNO and the body

| Run | Count | Content |
|---|---:|---|
| UNO -> front face | 5 | 4 LED + (female jumper ends on the LED legs), 1 GND to the front rail strip |
| UNO -> rear face | 7 | 5 LED +, 1 GND to the rear rail strip, 1 buzzer + |
| UNO -> rear sonar (on its shelf) | 4 | VCC, Trig, Echo, GND |
| UNO -> LCD | 4 | VCC, GND, SDA, SCL |

- The front face is about 23 cm ahead of the UNO's front edge. Common kit jumpers are 20 cm (kit length not checked), so front wires may need two jumpers joined (joint taped). **Superseded: see "Cover v5 check".**
- Ribs and spines in the laser design are 8 mm rims with open centres, so bundles can pass through.
- Lifting the body means unplugging the LED and buzzer wires (about 12 joints), or leaving enough slack to set the body beside the car. The body must never pull on a wire.
- Keep signal wires away from the motor leads and ESC; cross at right angles.

## 7. Tolerances

Calculated from the values above, not measured on the car. "Bottom edge" is the body's bottom edge height above the ground when fitted.

| Item | Allowed error | If exceeded | Absorbed by |
|---|---|---|---|
| LED holes, GND rail strips, buzzer | several cm | nothing; wires follow the holes | wiring |
| Light-sensor hole | about +/-10 mm | sensor sees less light | the on/off threshold is set with the body fitted |
| Wire lengths | any | too short | join two jumpers |
| LCD window 72 x 30 vs character area about 65 x 14 | +/-3 across, +/-8 along the car | character edges hidden | the LCD riser is placed under the window after the body is fitted |
| UNO clearance | bottom edge at least about 55-65 (UNO top 126-136 minus the 71 inner height at G 300-330) | body presses the jumper tips | thin the spine strip at that spot |
| Rear sonar notch height (notch top = bottom edge + 44; transducers H 95-111) | bottom edge at least 67 for the transducers, at least 78 to clear the full 15 deg cone (sensor face about 40 in front of the rear face) | sensor ranges the body; reverse is disabled | with the body on, start the car and select R: the dashboard's rear distance must read "-" or 100 cm or more; if not, cut the notch a few mm taller; **superseded: see "Cover v5 check"** |
| Rear sonar across (notch 71 wide, transducers span 42) | +/-14 for the transducers, about +/-2 for the full cone | same | centre the sensor; the 15 deg cone is a conservative rule, the dashboard check decides; **superseded: see "Cover v5 check"** |

Unknowns that shift these numbers:

- Plate height: scan 86, photo estimate 80-95. Everything tied to the sonar height moves with it, about +/-5.
- Wheel clearance at full steering lock: no figure; check on the car.

The one measurement that settles most rows: the bottom edge height with the body fitted.

## 8. Open requests to the body designer

1. **Light-sensor hole (stage 1, required)**: about 6 mm, roof directly above the CdS on the UNO's breadboard (around G 255-330, near the centre line). Exact spot to be marked on the car with the body fitted. **Superseded: see "Cover v5 check".**
2. **Body height on the car**: tell the electronics side the height of the body's bottom edge above the ground when fitted, so the LCD riser and the rear-sonar alignment can be set. **Superseded: see "Cover v5 check".**
3. **Wiper**: top-mounted SG90 on the windscreen panel with a 10 x 5 wire slot, or no wiper (team decision pending). **Superseded: see "Cover v5 check".**
4. **Camera (stage 2)**: lens hole of about 10 mm in the front face (FP) above the sonar holes, instead of the roof.
5. **Rear wire count**: the laser guide plans 6 wires to the rear; there are 7 (the buzzer adds one).
6. **Check with the real car**: wheels at full steering lock vs. the wheel arches; side plates at +/-86 vs. the car's bumpers and wheels; total MDF body weight (weigh it once cut); how the body is held on the car.

## 9. Reference files

| File | Content |
|---|---|
| `share/RC-racing-car-design.html` | Full electronics design (Korean): pins, breadboard layout, power, features |
| `CHASSIS-PRINT.md` | Earlier mount requirements, part fit table, assembly and print notes |
| `ENVIRONMENT.md` | Car hardware, power plan, parts order |
| `print/STL/` | Earlier 3D-printed cover with LCD window, rear sonar opening and camera opening; `RCchassis.stl` base |
| `print/index.html` | Before/after renders of the 3D cover changes |
