# RC car environment

Current hardware, wiring and power of the car as of 2026-12-02. Facts are tagged by how they are known:

- **[photo]** seen in `inputs/photos/car-hardware/`
- **[code]** read from `inputs/sketches/rc_car_wheel.ino` (final sketch)
- **[maker]** published by the manufacturer or a retailer (sources at the end)
- **[inferred]** concluded from the above; reason given
- **[unknown]** not published anywhere found; needs a measurement

## Parts

| Part | Identification | Key data |
|---|---|---|
| Battery | HAKER 4200mAh 2S 7.4V LiPo, 50-100C [photo] | Full 8.4V. Do not discharge below 6.4V (project rule). Balance plug: small white 3-pin (2S) [photo] |
| Main power connector | Tamiya type | ESC ships with a Tamiya plug [maker]; the car's connector is white, translucent, with a side latch, matching that plug [photo]. The battery mates with it, so it is Tamiya too [inferred] |
| ESC | VRX (Riverhobby) H0050 40A brushed ESC [inferred] | Matches the H0050 product photo part for part: orange finned heatsink, white SET button, black slide switch with white lever, motor bullet connectors in clear sleeves, Tamiya plug; the motor is also VRX [photo vs maker]. No model text is visible on the unit |
| ESC ratings | | Battery: 2S LiPo or 5-6 cell NiMH. Current: 40A per title; the same page also lists 50A continuous / 350A peak [maker, page is inconsistent] |
| ESC BEC | **5.6V, 2A** [maker] | Linear or switching type not stated |
| ESC low-voltage cutoff | Present [maker] | Threshold not published. Page lists "Battery cells setup", so the ESC may need to be set to LiPo [maker]; how to set it is not published [unknown] |
| ESC other protection | Over-temperature cutoff, "boot automatically detecting neutral", practice/climbing modes [maker] | |
| Motor | 540 brushed, VRX (TURBO label on side) [photo] | Wires 16AWG, soldered to ESC M+/M- |
| Steering servo | Dspower DS-S012 digital, sold as VRX part H0049, 3kg [maker] | Case about 40 x 20 x 38.5 mm, mounting holes 52 mm [maker]. Rated voltage not published [unknown]. VRX supplies it with its 1/10 cars together with ESCs of this BEC class, so 5.6V is its stock supply [inferred] |
| Controller | Arduino UNO R3 + kit proto shield (stacking female headers, no 3-pin servo rows) + 170-point mini breadboard [photo] | DC jack empty. UNO pins, including the three GND pins, are reachable on top of the shield |

The manual linked from the H0050 page (`research/vehicle-components/vrx-esc/vrx-45-60a-brushless-manual-linked-from-h0050-page.pdf`) is for a different product: a Tornado 45A/60A brushless ESC with a 5.9V/3A BEC and 6.2V cutoff. Its numbers do not apply to the H0050.

## Wiring [code + photo]

```mermaid
flowchart LR
    laptop["Laptop USB"] -->|"logic power, serial 115200<br>14-byte frame every 20 ms"| uno["UNO"]
    uno -->|D9| escsig["ESC signal (white)"]
    uno -->|D10| servosig["Servo signal (white)"]
    uno -->|"D7, driven HIGH"| pot["Pot"]
    pot -->|wiper| a0["UNO A0"]
    pot --- gnd["Breadboard GND rail"]
    uno ---|GND| gnd
    escgnd["ESC black, servo black"] --- gnd
    bec["ESC red, BEC 5.6V"] --> plus["Breadboard + rail<br>not connected to the UNO"] --> servored["Servo red"]
    batt["Battery"] -->|Tamiya| esc["ESC"] -->|"slide switch, bullets"| motor["Motor"]
    classDef car fill:#e8820c,stroke:#b86506,color:#fff
    classDef laptop fill:#2f6fd6,stroke:#1f4fa0,color:#fff
    classDef part fill:#fdf0e1,stroke:#e8820c,color:#151a22
    class laptop laptop
    class uno car
    class escsig,servosig,pot,a0,gnd,escgnd,bec,plus,servored,batt,esc,motor part
```

The balance plug is not connected.

| Rail | Source | Loads |
|---|---|---|
| Logic | Laptop USB 5V | UNO, pot |
| Servo | ESC BEC 5.6V / 2A | Steering servo |
| Drive | 2S LiPo via ESC | Motor |

All grounds are common. Free pins: D2-D6, D8, D11-D13, A1-A5. Breadboard GND rail has 1 free hole.

Sketch settings: ESC 1000-2000 us, neutral 1500 us held 3 s at boot; steering 1500 +/- 250 us (1250-1750 us); signal loss stops the car after 300 ms; gears D/R by paddle; no battery monitoring; ESC throttle calibration not yet run.

## Design values (no on-car testing)

The car will not be available for tests, so every unknown is replaced by a worst-case assumption with margin. Change a value only after a real measurement.

| Unknown | Assumed for design | Resulting rule |
|---|---|---|
| ESC low-voltage cutoff | Treat as absent (threshold unpublished, cell setting unknown) | Battery protection is handled outside the ESC (see Battery) |
| BEC voltage under load | Anywhere from 5.0V to 6.0V | Servo rail only. Every device on it must accept 4.8-6.0V; DS-S012 (stock pairing) and SG90 (rated 4.8-6.0V) both do. Nothing on the logic side touches it |
| BEC current | Plan against 1.0A continuous, half the 2A rating | Loads: steering servo and SG90 wiper only. Add a 470-1000uF capacitor across the servo rail. Code moves the wiper slowly (no full-speed sweeps) |
| ESC with no signal pulses | Unpublished. A board reset stops pulses: under a second after a power-on reset (bootloader wait), a few ms after a watchdog reset (Optiboot starts the sketch at once, which writes neutral before anything else) | Assume the ESC holds the last command until pulses return. One wheels-up check before the demo: run at low throttle, pull the ESC signal jumper, the motor must stop. If it does not, the USB cable (stage 2: the AA plug) and the LiPo must never be unplugged while the car is moving |
| ESC current | 40A (lower of the two published figures) | Stock 540 motor only; no hotter motor |
| ESC throttle calibration | Procedure unpublished | Do not run `CALIBRATE_MODE`. Keep 1000/1500/2000 us and the 3 s neutral at boot; the ESC auto-detects neutral [maker] |
| Steering end stops | Unknown; only 1300-1700 us has been exercised (test sketch); body rubs past about 15 deg | Set on the car on 2026-12-09: `STEER_RANGE_US = 750` and `STEER_REVERSE = true`, so the wheel's full turn reaches the servo's own end stops. The first value, 150 (about +/-13 deg), turned the wheels too little. With the body on, check at full lock that it does not rub |
| Throttle | Steering and speed untested on this setup | The pot sets the max output (0-100% of the ESC range; R gets 60% of it, 3rd gear all of it). Start with the pot at 50%: forward capped at 50% and reverse at 30%; raise only after driving |

## Power plan

Three separate supplies; grounds joined only where signals need them (UNO-ESC-servos). No soldering anywhere.

- **Logic:** 6 x AA alkaline holder (9V, DC plug) -> UNO DC jack -> onboard 5V regulator -> UNO, LEDs, both HC-SR04, HC-06, LCD, TCRT. The regulator turns the voltage difference into heat, so the load is budgeted:

  | Load | Estimate (mA) | Basis |
  |---|---:|---|
  | UNO board | 50 | ATmega328P + 16U2 + power LED |
  | LEDs, worst case (hazard 4 + brake 2 + reverse 1 + headlights 2 at 40%) | 65 | 330 ohm: red/yellow about 9 mA, white about 6 mA |
  | HC-SR04 | 15 | Only one fires at a time |
  | HC-06 | 40 | Peak while linked |
  | LCD with backlight | 40 | Typical 1602 backlight |
  | TCRT5000 | 40 | IR LED always on (module resistor) |
  | **Peak / typical** | **250 / about 180** | |

  At 180 mA the regulator dissipates about (8.4-5) x 0.18 = 0.6W, at the 250 mA peak with fresh cells about 1.1W: warm, inside its limits. Rules: headlights at 40% PWM except high beam, no new always-on loads, the area above the UNO stays open. Alkaline cells hold above the regulator's roughly 6.2V input floor for hours at this current.
- **Camera:** small power bank USB-A -> USB-TTL cable red/black -> ESP32-CAM 5V/GND (TX/RX unconnected while driving). Not joined to the UNO.
- **Servo rail:** ESC BEC 5.6V -> steering servo, SG90 wiper, 470uF capacitor. Never joined to the UNO 5V.
- The car LiPo feeds only the ESC; the BX100 sits on the balance lead.
- Power-on order: wheels lifted -> AA plug into UNO, camera cable into power bank -> LiPo -> ESC switch. Off in reverse; always unplug the LiPo **and the BX100** (it draws from the balance lead and would drain a stored pack).
- Uploading: unplug the HC-06 (shares D0/D1), connect USB. With the AA pack plugged in the UNO switches to it automatically. The HC-06 TX drives D0 against the USB chip's 1k series resistor; this is the common UNO + HC-06 wiring, and the USB cable is the fallback if it misbehaves.
- Fallback if Bluetooth fails: plug the USB cable in and drive wired; same frame format, same sketch.

## Battery

Two independent layers, because neither can be verified on the car:

1. **BX100 alarm** on the balance plug, set to 3.5V/cell (7.0V). Works with no code and no calibration. Unplug it after every session.
2. **Run timer** in the sketch: warning at 8 minutes, output locked at 10 minutes until reset. 4200mAh at 80% usable is 3360mAh; even at an assumed 15A average that lasts about 13 minutes.

The sketch does not measure the LiPo (that needs a tap on the main lead). After use, a resting pack at or below 7.4V (3.7V/cell, BX100 display) means stop and charge. Never go below the 6.4V project floor.

## Parts plan (DeviceMart, VAT incl.)

**Decision (2026-12-02):** the professor places one combined order with every item below. Expected arrival Tue 12-08 to Wed 12-09 (longest lead 3-4 business days, counted from Thu 12-03), the same days as the evaluation on **Wed 2026-12-09**. Stage 1 (R3 kit only, laptop USB power and control) is therefore the build that must be complete and demo-ready on its own; stage 2 parts are added only if they arrive in time. Nothing in stage 1 depends on a stage 2 part.

The LiPo's present charge is unknown and the charger may arrive on the evaluation day: borrow a 2S balance charger (lab, car owner, RC shop) to top the pack up before 12-09 if the ordered one is late.


Constraints: no soldering iron (jumpers, breadboard, plugs only), delivery within 1-3 days, no on-car testing. Prices, lead times and specs read from each product page on 2026-12-02.

| Part | No. | Price | Lead | Checked |
|---|---|---:|---|---|
| 1602 I2C LCD | 12500006 | 3,850 | 1-2 d | I2C backpack soldered on, 4 male pins (photo) |
| HC-SR04 (front) | 1076851 | 1,210 | 1-2 d | 5V, male pins |
| TCRT5000 module | 1362013 | 990 | 1-2 d | Male pins (photo) |
| HC-06 SZH-EK010 | 1278220 | 7,370 | 1-2 d | 4-pin carrier with regulator; RX gets 1k/2k divider (kit resistors) |
| M/F jumpers 40P | 1321195 | 935 | 1-2 d | |
| F/F jumpers 40P 20 cm | 1321192 | 935 | 1-2 d | LED legs plug into the sockets; fold each leg tip back on itself first so the thin leg grips, then fix the joint with tape or hot glue |
| 470uF capacitor x2 | 1340 | 132 | 1-2 d | Servo rail; one spare |
| BX100 LiPo alarm | 16080818 | 5,500 | 2-3 d | 2-8S, alarm 2.7-3.8V/cell |
| 6 x AA holder, 9V, DC 5.5x2.1 plug | 12784863 | 1,760 | 2-3 d | 58 x 93 x 16 mm |
| ESP32-CAM (OV3660) | 14121232 | 16,500 | 1-2 d | Male headers soldered (photo); 180-310 mA at 5V |
| USB-TTL cable | 1164522 | 2,090 | 1-2 d | Female DuPont ends (photo); camera upload, then camera power |
| Power bank Coms G Power 5000 mAh SR2244 | 12539590 | 10,010 | 2-3 d | 5V 2A USB-A; 68 x 138 x 10 mm, 115 g (spec table) |
| Energizer AA alkaline 4-pack (LR6-4BP) x3 | 2764 | 9,900 | 2-3 d | 12 cells: one set of 6 for build and checks, a fresh set for the demo |
| ROBOTIS LBC-10 balance charger | 24383 | 25,850 | 3-4 d | See below |
| 12V 2.5A adapter HP1225, 5.5 x 2.5 mm | 15834962 | 7,920 | 3-4 d | Charger supply, KC |
| **Total** | | **94,952** | | Over 66,000: free shipping. Everything arrives within 3-4 days |

On hand (user, 2026-12-02): laptop with USB-C, internet and Bluetooth; USB-C to USB-B cable for the UNO; the car; the R3 kit. No soldering iron, no multimeter, no charger.

**LiPo charger (DeviceMart, on the same order).** ROBOTIS LBC-10 (no. 24383, 25,850, 3-4 d): a 2S/3S lithium balance charger (label "Intelligent Lithium Balance Charger, for 2S/3S cells") with white JST-XH-type balance ports, so it charges the pack through its balance plug with no main-lead adapter [photo]. Input 10-18V, 2S output 8.4V at 1.1A [maker]: the 4200 mAh pack takes about 4-4.5 h, at a gentle 0.26C. Its own supply (PS-10) has a 6-week lead; it uses a 5.5 x 2.5 mm plug [maker: ROBOTIS], so a domestic KC 12V 2.5A adapter with the same plug replaces it: HP1225 (no. 15834962, 7,920, 3-4 d). 12V x 2.5A = 30W against about 11W needed.

Charge only while someone is watching, on a non-flammable surface (tile, metal tray); never charge a warm or swollen pack; unplug the pack when the LED turns green. DeviceMart sells no LiPo safety bag.

R3 kit = LK Embedded Arduino Uno R3 Advanced Kit (goodsNo=1088): 10 each of 220, 330, 1k, 2k ohm; 1602 LCD with I2C adapter; 5 mm LEDs (5 each colour); SG90 only with option 2. Check in the R3 kit: at least 3 x 1k resistors (HC-06 divider), nine 330 ohm resistors (one per LED), and breadboard room for about 12 resistors; if the shield's mini breadboard is full, mount the kit's larger breadboard on the deck.

The USB-TTL cable is a PL2303TA cable: red +5V, black GND, white RXD, green TXD [maker]; its logic is 3.3V, the same design as Adafruit's cable [inferred].

Dropped: TF-Luna (level converter needs soldered headers), TCS34725 (breadboard holes need soldering; the cable end type is unverified), LM2596/fuse/diode tap on the LiPo (soldering), MLX90614 (thresholds unverifiable), larger power banks (do not fit beside the UNO), smaller ones (4-5 day lead).

## Feature rules

Every automatic intervention only removes power (throttle to neutral or a lower cap); none adds throttle or steering. The I2C bus and the main loop are guarded in code: a Wire timeout (`WIRE_TIMEOUT_US`) switches the LCD off and the car keeps driving, and the hardware watchdog resets the board (outputs go to neutral) if the main loop itself hangs, instead of holding the last output. Sensor-driven features whose thresholds cannot be tuned on the car start with wide margins: AEB (front HC-SR04, measured every 60 ms in forward gears; the rear one only in R) lowers the throttle cap linearly from 250 cm to zero at 100 cm, and below 100 cm with the gap closing sends one brake pulse (the same one-shot rule as the pedal) and then neutral. Assumed for sizing, both unverified: about 4 m/s at the 50% cap and about 4 m/s^2 braking, which needs about 2 m plus 0.4 m of sensor delay to stop; AEB is therefore an aid, not a guarantee, and the driver's brake stays primary; wheel speed (TCRT5000) is displayed but not used for safety decisions. Cruise control is dropped (needs closed-loop speed tuning).

## Sources

- VRX H0050 product page: https://www.vrx-racing.com/40a-brushed-esc-electronics-speed-controller-for-1-10-scale-electric-rc-car-h0050.html (page text saved in `research/vehicle-components/vrx-esc/vrx3_out.txt`)
- AliExpress listing title "40A brushed ESC 2A/5.6V ... VRX H0050": https://ko.aliexpress.com/item/1005004551065818.html
- DS-S012 listing (Swedish retailer, fits VRX Sword/Beetle): https://stroms-rc.se/product/dspower-ds-s012-digitalt-servo
- eBay listing title "Dspower servo DS-S012 3kg - H0049": https://www.ebay.ca/itm/395056408582
- VRX Italy H0049 3kg servo page (dimensions): https://www.vrxracing.it/prodotto/servo-da-3kg-vrx-cod-h0049-pz-1/
- Linked manual (different product): https://www.vrx-racing.com/uploads/file/20260107/45-60a-esc-manual.pdf
