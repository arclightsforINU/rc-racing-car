{
// 3D views of the stage 1 build, and of stage 2 (its parts, and the stage 1 items it moves) by the stage buttons. One scene builder serves both, so they cannot disagree: #board3d shows the
// UNO stack and every part wired to it in detail, where each sits in the car, without the body, wheels or
// battery; #model3d adds those. The stage buttons show stage 1, stage 2, or stage 2 with what it adds or moves solid and
// the rest dimmed, as the stage 2 drawings do; a section's data-stage-start picks the first one. three.js is fetched once, when either section nears the screen or its button
// is pressed: the page is already heavy and is often opened on phones.
// Frame of every number below: docs/RC-car-body-brief.md section 2. G = mm rearward from the nose,
// Y = mm left of the centre line (left as seen from the driver's seat), H = mm above the ground.
// Source tags: [b] the brief, [m] measured (maker spec, kit, the aligned phone scan), [p] this page's plan and
// drawings, through D (design/scripts/model3d_data.py), [a] assumed; the page lists the assumed shapes.
const D = /*@@M3D_DATA@@*/null;
// Body (cover v5): flat parts, kerf-bent skins and the marks the rest of the page places things against, from
// design/scripts/cover.py. Frame: G, Y, H mm of the brief; a drawn 2D point (x, y) of a part sits at o + x*u + y*v.
const COVER = /*@@COVER_DATA@@*/null;
const SECS = [...document.querySelectorAll('section.m3d')];
if (SECS.length && D && COVER) {
const LIB = 'https://cdn.jsdelivr.net/npm/three@0.147.0/';
const LIBS = [['build/three.min.js', 'sha384-vV17nr/rMaJqmeZkFUzXLpHdQ+ME5QHKdydaqqN+3Ga39RJlNrTatJxHwGV4ml2C'],
  ['examples/js/controls/OrbitControls.js', 'sha384-I0DMsfimAPIqWT8lF+oA997gRgdUi3jhidoTq3fN0zmn35smXZukD01FLnsPRU9i']];
const IN = 25.4;

// ---- positions ------------------------------------------------------------------------------------
const MK = COVER.marks;
const FACE_OF = {F: 'front', R: 'rear'};
const BOT = MK.base;       // body bottom edge H [cover v5]
const PLATE = 86;          // deck plate top [b]
const [UNO_L, UNO_W] = D.uno.map(v => v * IN);
const UNO_G1 = 326.8;      // USB edge at the rear [b]; the UNO centred in G 255-330 [b]
const UH = PLATE + 10;     // UNO board bottom: brass standoffs 10 [a]
const SH = UH + 1.6 + 11;  // proto shield bottom: resting on the 10.9 USB jack [m]; PCBs 1.6 [m]
const TOP = SH + 1.6 + 8.5;  // top of the shield's sockets and of the mini breadboard, both 8.5 [m]
const HOUSING = 14;        // dupont housing [m]
const LEAD = 5;            // a wire leaves its housing straight for this long before it bends
const OVER = TOP + 2 + HOUSING + 8;   // wires crossing the board pass this high, over the housings standing in it
const CAR = {
  wheelR: 35, wheelW: 26, axle: [72, 336], wheelY: 86,   // dia 70 [b]; axles and track from the scan [m]; width [a]
  plate: {g: [67, 367], y: 30, t: 3},                    // 60 x 300 [b]; front end from the scan [m]; 3 thick [a]
  battery: {g: [120, 259], y: [-23.5, 23.5], h: [12, 37]},   // under the plate [b]; size and spot [a]
  esc: {g: [270, 312], y: [5, 40], h: [15, 35]},            // [a]
  servo: {g: [92, 112], y: [-20, 20], h: [25, 63.5]},       // 40 x 20 x 38.5 [m]; spot [a]
};
const uno = (x, y) => [UNO_G1 - x, UNO_W / 2 - y];        // mm from the USB edge and the digital edge -> G, Y
const atIn = ([x, y], h) => [...uno(x * IN, y * IN), h];
const sock = s => atIn(D.sockets[s], TOP);
const hole = h => atIn([D.cols[h.slice(1) - 1], D.rows[h[0]]], TOP);
const HOLES_MM = [[13.97, 50.8], [15.24, 2.54], [66.04, 45.72], [66.04, 17.78]];   // UNO R3 mounting holes [m]
const BB = {mx: D.bb[0], my: D.bb[1]};      // mini breadboard margin around its hole grid: a 47 x 35 board [m]
// Lamps: long-leg wire hole, face, Y of the lamp, colour (parts.py), and for a lamp in a new hole the Y of the existing
// hole whose height it copies [p: the two rear brake holes are drilled or moved to the turn lamps' height]. The hole
// height H comes from the face's marks.
const LEDS = [['j1', 'F', 63.5, 'w'], ['j2', 'F', -63.5, 'w'], ['j3', 'F', 74.5, 'y'],
  ['j4', 'F', -74.5, 'y'], ['j5', 'R', -74, 'y'], ['j6', 'R', 75, 'y'],
  ['j7', 'R', 63.5, 'r', 75], ['j8', 'R', -63.5, 'r', -74],
  ['j9', 'R', -59.5, 'w']].map(([j, f, y, col, ref = y]) => [j, f, y, MK[FACE_OF[f]].holes.find(h => Math.abs(h[0] - ref) < .6)[1], col]);
// Holes of the faces: those a lamp is put in, the brake lamps' two new holes (not in the file), and the 5 mm holes no lamp
// can use (the rear's outer pair sits over RP's leg slots, so the side panels are directly behind them).
const HOLE_R = MK.rear.holes[0][2] / 2;
const sameHole = (f, y, h) => MK[FACE_OF[f]].holes.some(q => Math.abs(q[0] - y) < .6 && Math.abs(q[1] - h) < .6);
const NEW_HOLES = LEDS.filter(l => !sameHole(l[1], l[2], l[3]));
const UNUSED_HOLES = Object.keys(FACE_OF).flatMap(f => MK[FACE_OF[f]].holes
  .filter(q => q[2] < 6 && !LEDS.some(l => l[1] === f && Math.abs(l[2] - q[0]) < .6)).map(q => [f, q[0], q[1]]));
const LAMP = {w: '#f4f6f8', y: '#f2c200', r: '#f05a5f'};
const FACE = {F: {g: MK.front.g, in: MK.front.inside}, R: {g: MK.rear.g, in: MK.rear.inside}};   // g: inner face; in: direction into the car along G
const THICK = {acrylic3: 3, mdf3: 3, acrylic2: 2};
// 5 mm LED pushed in from inside: the rim rests on the face's inner surface, the body and dome go out through the hole.
// Depths are mm into the car from the inner face; the dome tip is 8.6 above the rim's underside [a].
const LED = {r: 2.5, rim: 2.9, rimT: 1, len: 8.6, seat: 13};
// GND rail strips, 165 x 9 x 8.5 [b], whole (the team has no saw to cut them): one per face, centred, taped by its back
// to the face's inside, holes facing in, - line on top; heights H [p] (rail.py). The two strips of one 830 breadboard. Their
// length nearly fills the 167.5 between the side panels. The front one runs under the lamps and over the top of the
// stage 2 sonar holes and the bottom of the camera hole; R1 leaves no room above the lamps (6.6 behind the face). The
// rear one bridges the opening, below the sonar.
const RAIL = {len: 165, w: 9, t: 8.5, pitch: 2.54};
const strip = (f, h0, h1) => ({f, y: [-RAIL.len / 2, RAIL.len / 2], h: (h0 + h1) / 2, w: h1 - h0});
const STRIPS = {F: strip('F', ...D.rail.h.F), R: strip('R', ...D.rail.h.R)};
const minusRow = f => STRIPS[f].h + RAIL.pitch / 2;
// A lamp's short leg bends to its strip's - line when that is this near in height [a]; the reverse lamp, 31 mm under the
// other rear lamps, is not, and a female jumper takes its short leg to the strip.
const LEG_REACH = 12;
const legReaches = ([, f, , h]) => Math.abs(minusRow(f) - h) <= LEG_REACH;
const BUZZ = {y: -50, r: 6, h: 9.5};      // dia 12 [b]; right of the opening, upright just above the rear strip, its side taped to the face [a]
const USB = {plug: 26, boot: 8, r: 2.3};   // the kit's A-B cable: B plug body out of the jack and its boot [a]; dia 4.6 [a]
// The holder 51 x 15 x 34 [b], centre +17 [b], stands on a 3 mm MDF shelf taped on the plate and reaching past its end
// (white mounts fill the space under the plate's ends), as far back as the jumpers on its pins (11 in front of its back)
// stay 1.7 clear of RP while the body is lowered on. Its cans then poke out of RP's opening. The shelf leaves room on the
// cable's side, between the plate end and the holder, for the USB cable to drop (parts.py). G is the holder's back.
const SHELF = {g0: UNO_G1 + 10, t: 3, notch: {g0: CAR.plate.g[1] + 5, y: 7}};
const SONAR = {g: MK.rear.g + 8, h: PLATE + SHELF.t + 17};
// LCD 80 x 36 [b] under the window, centred on its mark along G, lying flat with its glass face 2.4 under the window's
// lowest corner (on the skin's mid-surface), about 1 under the inner surface over the LCD's front end [a]. The module is 20 deep with its I2C board [a], so the riser top
// is the glass face minus 20 and the riser height is set by the fitted body; the riser footprint is [a].
const LCD = {len: 80, w: 36, glass: Math.min(...MK.lcdWindow.corners.map(c => c[2])) - 2.4, depth: 20, foot: [40, 30]};
LCD.g = [MK.lcdWindow.at[0] - LCD.len / 2, MK.lcdWindow.at[0] + LCD.len / 2];
LCD.top = LCD.glass - LCD.depth;           // riser top H
LCD.riser = LCD.top - PLATE;
// Servo-type 3-pin plugs lying on the plate in front of the UNO, sockets facing it [a]; pins: signal, +, -. The jumpers'
// pins (2) and housings point at the UNO, so the plugs sit far enough forward for the wires to turn up in front of its edge.
const PLUG_UP = UNO_G1 - UNO_L - 4;
const PLUG_G = PLUG_UP - LEAD - HOUSING - 2;
const PLUGS = {esc: {y: -7, c: ['#f2f2f2', '#d9363e', '#1b1b1b']}, steer: {y: -16, c: ['#f2f2f2', '#d9363e', '#1b1b1b']},
  wiper: {y: -25, c: ['#e8820c', '#d9363e', '#7a4a1e']}};
const plugPin = (p, i) => [PLUG_G, PLUGS[p].y + 2.54 - 2.54 * i, PLATE + 1.25];
// The pot lies on its back (shaft up) on the plate in front of the UNO, left side, on foam tape [a]. Its pins point
// toward the nose: toward the UNO the jumpers' housings would reach under the UNO's front edge, and sideways they
// would hit the servo plugs. This is the nearest spot that clears the LCD riser, the ESC cable and the plate edge.
// Pins 1, 2, 3 are numbered seen from the shaft end with the pins down: with the pins toward the nose that is
// from the car's right (pin 1) to its left (pin 3).
const POT_AT = {g: 236, y: 21.5};
const FOAM = 1;
// CdS GL5528 on a stand on the deck plate directly under the 6 mm light hole of skin K6R (marks.cdsHole: inner point and
// outward normal), its face looking up through the hole 2 mm under the skin's inner surface [a]. The stand is a thick-paper
// triangular tube 8 mm a side [a]; its height is set after the body is fitted, as for the LCD riser. Head 5.1 x 4.3 x 2.4 [m];
// the legs bend over the stand's rim and hang down outside its flat -Y side, away from the LCD wires that pass its other
// sides, 12 mm of them bare for the jumpers' female ends, which come up along the stand [a].
const CDS = {l: 5.1, w: 4.3, t: 2.4, leg: 12, under: 2, side: 8};
const CDS_N = MK.cdsHole.normal;
const CDS_AT = MK.cdsHole.at.map((v, i) => v - CDS_N[i] * CDS.under);      // face centre
const CDS_BACK = CDS_AT.map((v, i) => v - CDS_N[i] * CDS.t);               // centre of the head's underside
const cdsLeg = i => [CDS_BACK[0] + (i ? 1.4 : -1.4), CDS_BACK[1] - CDS.side / (2 * Math.sqrt(3)) - 2, CDS_BACK[2] - CDS.leg];   // 2 out: a housing's half and the paper
const potPin = n => [POT_AT.g - D.pot.axis_to_shoulder - 5, POT_AT.y + (n - 2) * D.pot.pin_pitch,
  PLATE + FOAM + D.pot.depth - D.pot.pins_back];       // 5 mm behind where the female housing's front stops: against the terminal block

const face = f => d => FACE[f].g + FACE[f].in * d;                  // G at depth d into the car from the face's inner surface
const railRow = (f, y) => [face(f)(RAIL.t), y, minusRow(f)];   // - line hole on a strip's face
const lampAt = ([, f, y, h]) => [face(f)(LED.seat), y + 1.27, h];  // long-leg tip, inside the face
const lampMinus = ([, f, y, h]) => [face(f)(LED.seat), y - 1.27, h];   // short-leg tip, when it is left straight
const lcdPin = i => [LCD.g[1] - 2, 3.81 - 2.54 * i, LCD.top + 4];                  // GND, VCC, SDA, SCL; tips toward +G
const sonarPin = i => [SONAR.g - 11, 3.81 - 2.54 * i, SONAR.h + 16];              // VCC, Trig, Echo, Gnd; tips up
const BUZZ_ROW = minusRow('R');
const buzzPlus = () => [face('R')(RAIL.t + 4.5), BUZZ.y, BUZZ_ROW - 5];                    // + leg tip, pointing down
const lane = (i, y0) => y0 - 2.2 * i;
// Bundles: front along the plate's right edge, rear over the USB plug (parts.py "선 묶음"). Routes give only the
// middle of a wire; its ends leave their plug along the plug's own direction.
const front = i => () => [[UNO_G1 - UNO_L, lane(i, -20), OVER], [250, lane(i, -20), 100], [175, lane(i, -20), PLATE + 4], [80, lane(i, -20), PLATE + 4]];
// Rear: back over the USB plug, across under the roof spines in front of R8 (G 372), then down beside the opening.
const rear = i => (s, e) => [[338, lane(i, s[1] * .5 + 4), 126], [370, lane(i, 6), 124], [372, e[1], 118], [372, e[1], e[2] + 8]];
const via = (...pts) => () => pts;
// Plug jumpers: over the board, then down in front of the UNO's edge to the plug.
const toPlug = (s, e) => [[(s[0] + e[0]) / 2, (s[1] + e[1]) / 2, OVER], [PLUG_UP, e[1], OVER], [PLUG_UP, e[1], e[2] + 8]];
const lcdVia = (dg, y) => via([LCD.g[1] + dg, y, LCD.top + 9]);   // between the shield's sockets and the pins, over the plate's parts
// Ends: a male pin pushed into a hole or socket, or a female housing pushed over a pin. Each gives the
// point where the wire leaves its housing and the direction it leaves in.
const UP = [0, 0, 1], DOWN = [0, 0, -1], FWD = [1, 0, 0], BACK = [-1, 0, 0];
const male = (p, d = UP) => ({male: p, d});
const female = (p, d) => ({female: p, d});
const into = f => [FACE[f].in, 0, 0];
// Where the numbered wires that leave the board end, by breadboard hole (bb.py names the part at each).
const HOLE_TO = {
  c10: [female(sonarPin(0), UP), ['sonar'], via([360, 4, 127], [386, 4, 127])], d10: [female(lcdPin(1), FWD), ['lcd'], lcdVia(8, 2)],
  d14: [female(lcdPin(0), FWD), ['lcd'], lcdVia(10, 4)], j15: [female(buzzPlus(), DOWN), ['buzz'], rear(6)],
  f13: [male(plugPin('esc', 1), FWD), ['esc'], toPlug], g13: [male(plugPin('steer', 1), FWD), ['steer'], toPlug], h13: [male(plugPin('wiper', 1), FWD), ['wiper'], toPlug],
  g14: [male(plugPin('esc', 2), FWD), ['esc'], toPlug], h14: [male(plugPin('steer', 2), FWD), ['steer'], toPlug], i14: [male(plugPin('wiper', 2), FWD), ['wiper'], toPlug],
  ...Object.fromEntries(LEDS.map((l, i) => [l[0], [female(lampAt(l), into(l[1])), [l[0]], l[1] === 'F' ? front(i) : rear(i - 4)]])),
  // CdS jumpers: out of e10 and e11 to the legs under the roof.
  e10: [female(cdsLeg(0), DOWN), ['cds'], (s, e) => [[(s[0] + e[0]) / 2, (s[1] + e[1]) / 2, 132]]],
  e11: [female(cdsLeg(1), DOWN), ['cds'], (s, e) => [[(s[0] + e[0]) / 2, (s[1] + e[1]) / 2, 132]]],
  // Pot jumpers: out of the hole, forward over the pot, down to its pins.
  ...Object.fromEntries(Object.entries(D.potPin).map(([h, n]) => [h, [female(potPin(n), BACK), ['pot'], (s, e) => [[(s[0] + e[0]) / 2 + 10, (s[1] + e[1]) / 2, 126], [e[0] - 14, e[1], e[2] + 10]]]])),
};
// Where the sockets wired straight to a part end (real.py DIRECT), and the part they belong to.
const SOCK_TO = {
  D3: [male(plugPin('wiper', 0), FWD), 'wiper', toPlug], D9: [male(plugPin('esc', 0), FWD), 'esc', toPlug], D10: [male(plugPin('steer', 0), FWD), 'steer', toPlug],
  D8: [female(sonarPin(1), UP), 'sonar', via([360, 1.5, 126], [386, 1.5, 126])], D11: [female(sonarPin(2), UP), 'sonar', via([360, -1, 125], [386, -1, 125])],
  A4: [female(lcdPin(2), FWD), 'lcd', lcdVia(12, -8)], A5: [female(lcdPin(3), FWD), 'lcd', lcdVia(14, -10)],
  // UNO GND wires, one per strip: the front's on the right (the bundle runs along the plate's right edge), the rear's on the left; the holes in use are listed in the page
  'GND@1.7': [male(railRow('F', D.rail.F.gnd), into('F')), 'railF', front(4)], 'GND@1.14': [male(railRow('R', D.rail.R.gnd), into('R')), 'railR', rear(5)],
};
const tagsOf = key => (D.tag[key] || '').split(' ').filter(Boolean);
// Part ids (INFO keys) for what is not wired through a numbered hole, with the functions it serves.
const STRIP_TAGS = {railF: ['gnd', '~head', '~turn'], railR: ['gnd', '~tail', '~turn', '~rev', '~buzz', '~sonar']};

// ---- page text -----------------------------------------------------------------------------------
// Info line sources on this page, so the views and the page cannot disagree. c: part card in #stage1-parts,
// f: function card in the stage 1 check (#dcards), r: row of the card's table, l: photo marker letter,
// ft: title from the function card, o: list label (n: the body; its text is the request list) or a suffix
// telling the two strips apart. Wires (w1...) read the numbered list "번호별로 꽂는 것"; functions read #dcards.
// Stage 2 wire keys: a moved stage 1 wire keeps its number but not its hole, so its stage 2 end has a key of its own.
const wireKey2 = h => 'w' + D.stage2.wires[h] + (h in D.stage2.moved ? 's2' : '');
const INFO = {
  ...Object.fromEntries(LEDS.map(([j, f]) => [j, {c: 'pt-led', f: tagsOf(j)[0], r: j, l: f === 'F' ? 'A' : 'B'}])),
  r330: {c: 'pt-res', r: '330Ω'}, r220: {c: 'pt-res', r: '220Ω'}, r10k: {c: 'pt-res', r: '10kΩ'},
  cap: {c: 'pt-cap'}, pot: {c: 'pt-pot', f: 'pot'}, cds: {c: 'pt-cds', f: 'cds'},
  uno: {c: 'pt-uno', f: 'all', l: 'D'}, lcd: {c: 'pt-lcd', f: 'lcd', l: 'E'}, sonar: {c: 'pt-sonar', f: 'sonar', l: 'C'},
  buzz: {c: 'pt-buzz', f: 'buzz'}, wiper: {c: 'pt-sg90', f: 'wiper'},
  railF: {c: 'pt-rail', f: 'gnd', l: 'A', o: ' (앞)'}, railR: {c: 'pt-rail', f: 'gnd', l: 'B', o: ' (뒤)'},
  esc: {c: 'pt-plug', f: 'esc', ft: 1, l: 'F'}, steer: {c: 'pt-plug', f: 'steer', ft: 1}, battery: {l: 'F'},
  usb: {f: 'usb', l: 'G'}, body: {n: 1, o: '덮개'},
  sonarF: {c: 'pt2-sonar'}, cam: {c: 'pt2-cam'}, hc06: {c: 'pt2-hc06'}, tcrt: {c: 'pt2-tcrt'}, aa: {c: 'pt2-aa'}, bank: {c: 'pt2-bank'},
  bx100: {c: 'pt2-bx100'}, cap2: {c: 'pt2-cap'}, r1k: {c: 'pt2-hc06'}, r2k: {c: 'pt2-hc06'},
  ...Object.fromEntries(Object.entries(D.stage2.wires).map(([h, n]) => [wireKey2(h), {w: n, h, moved: h in D.stage2.moved}])),
  ...Object.fromEntries(Object.entries(D.wires).map(([h, n]) => ['w' + n, {w: n, h}])),
};
const pcard = id => id && document.getElementById(id);
const fcard = id => id && document.querySelector(`#dcards article[data-id="${id}"]`);
const locLi = l => l && [...document.querySelectorAll('#stage1-parts .locs li')].find(li => li.querySelector('.loc')?.textContent === l);
const wireLi = n => [...document.querySelectorAll('ol.wires li')].find(li => li.querySelector('.wn')?.textContent === String(n));
// A stage 1 wire that stage 2 moves is told by its step in the stage 2 section's list of changes.
const movedLi = n => [...document.querySelectorAll('#stage2-moves li')].find(li => li.querySelector('.wn')?.textContent === String(n));
const own = el => el?.querySelector('h3')?.firstChild?.textContent.trim() || '';
const ddOf = el => el && [...el.querySelectorAll('dt')].find(dt => /^꽂는 (곳|것)$/.test(dt.textContent.trim()));
const rowOf = (el, r) => el && [...el.querySelectorAll('tbody tr')].find(tr => tr.cells[0].querySelector('b')?.textContent === r);
const line = (...nodes) => { const p = document.createElement('p'); p.append(...nodes.filter(Boolean)); return p; };
const kspan = t => { const s = document.createElement('span'); s.className = 'm3k'; s.textContent = t; return s; };
const bold = t => { const b = document.createElement('b'); b.textContent = t; return b; };
const clones = el => [...el.childNodes].map(n => n.cloneNode(true));
// Body parts (cover v5), by the ids of the laser-cut files: name and material for the info line.
const PART_NAME = [[/^FP$/, '앞면 판'], [/^RP$/, '뒷면 판'], [/^R1$/, '보닛 가로 뼈대'], [/^R\d$/, '가로 뼈대'], [/^P[LR]\d$/, '옆판'],
  [/^S[LR]\d$/, '지붕 세로 뼈대'], [/^K/, '홈을 내어 휘게 한 MDF 덮개판'], [/^LCDW$/, 'LCD 창 덮개']];
const MATERIAL = {acrylic3: '아크릴 3mm', mdf3: 'MDF 3mm', acrylic2: '아크릴 2mm'};
const MATERIAL_OF = Object.fromEntries([...COVER.panels, ...COVER.skins].map(p => [p.id, p.material]));
const partInfo = id => {
  const [base, strip] = id.split('#'), name = PART_NAME.find(([re]) => re.test(base))[1];
  return {t: base, col: '', ps: [line(bold(base + (strip ? ` 띠 ${strip}` : '')), ' ', name), line(kspan('재료'), MATERIAL[MATERIAL_OF[id]])]};
};
// Title, colour and paragraphs of a part, wire or function, or null when the page lacks its sources.
const describe = key => {
  if (key.startsWith('part:')) return partInfo(key.slice(5));
  const f0 = !INFO[key] && fcard(key);
  if (f0) return {t: own(f0), col: f0.style.getPropertyValue('--c'), ps: [line(bold(own(f0)), ' ', f0.querySelector('.pl')?.cloneNode(true)), line(f0.querySelector('p').textContent)]};
  const s = INFO[key];
  if (!s) return null;
  if (s.w) {
    const li = (s.moved ? movedLi : wireLi)(s.w), wn = li?.querySelector('.wn');
    return li && {t: `${s.w}번 선 (${s.h})`, col: wn.style.getPropertyValue('--c'), ps: [line(bold(`${s.w}번 선`), ' ', ...clones(li).slice(1))]};
  }
  const c = pcard(s.c), f = fcard(s.f), row = rowOf(c, s.r), li = locLi(s.l);
  if (s.n) {
    const note = document.getElementById('body-asks');
    return note && {t: note.querySelector('b').textContent, col: '', ps: [line(note.querySelector('ul').cloneNode(true))]};
  }
  const title = row && s.c === 'pt-led' ? row.cells[1].textContent : row ? `${own(c)} ${row.cells[0].textContent}` : s.ft ? own(f) : own(c) || own(f);
  const badge = li?.querySelector('.loc');
  if (!title) return li && {t: li.lastChild.textContent.replace(/^[^:]*:\s*/, '').split('.')[0], col: badge.style.getPropertyValue('--c'), ps: [line(badge.cloneNode(true), li.lastChild.textContent)]};
  const ps = [line(bold(title), ' ', f?.querySelector('.pl')?.cloneNode(true))];
  if (li) ps.push(line(badge.cloneNode(true), li.lastChild.textContent));
  if (f) ps.push(line(f.querySelector('p').textContent));
  if (row && s.c === 'pt-led') ps.push(line(...[0, 2, 3].flatMap(i => [kspan(c.querySelectorAll('thead th')[i].textContent), ...clones(row.cells[i]), ' '])));
  else if (row) ps.push(line(kspan(c.querySelectorAll('thead th')[3].textContent), ...clones(row.cells[3])));
  else { const dt = ddOf(c); if (dt) ps.push(line(kspan(dt.textContent), ...clones(dt.nextElementSibling))); }
  return {t: title, col: f?.style.getPropertyValue('--c') || c?.style.getPropertyValue('--c') || '', ps};
};

// ---- loading -------------------------------------------------------------------------------------
const loadScript = ([path, sri]) => new Promise((ok, no) => {
  const s = Object.assign(document.createElement('script'), {src: LIB + path, integrity: sri, crossOrigin: 'anonymous'});
  const t = setTimeout(() => no(new Error('timeout')), 30000);
  s.onload = () => { clearTimeout(t); ok(); };
  s.onerror = () => { clearTimeout(t); s.remove(); no(new Error(path)); };
  document.head.append(s);
});
let libs = null;             // one fetch for both views; a failed fetch is forgotten so "다시 시도" fetches again
const loadLibs = step => libs || (libs = (async () => {
  if (!window.THREE) { step(0, '3D 라이브러리를 불러오는 중 (1/3)'); await loadScript(LIBS[0]); }
  if (!THREE.OrbitControls) { step(1, '조작 도구를 불러오는 중 (2/3)'); await loadScript(LIBS[1]); }
})().catch(e => { libs = null; throw e; }));
const hasGL = () => {
  try { const c = document.createElement('canvas'); return !!(c.getContext('webgl2') || c.getContext('webgl')); } catch (e) { return false; }
};

// What differs between the two views. A view: id, label, camera direction (G, Y, H from the target) and the
// G, Y, H box it frames.
// The car view frames the body's extent in G and H, taken from its parts, and the wheels' width in Y.
const EXTENT = [0, 1, 2].map(i => [...COVER.panels.flatMap(p => p.outline.map(([x, y]) => p.o[i] + x * p.u[i] + y * p.v[i])),
  ...COVER.skins.flatMap(p => p.at.map(q => q[i]))]).map(v => [v.reduce((a, b) => Math.min(a, b)), v.reduce((a, b) => Math.max(a, b))]);
// The board view's whole frame reaches the front strip (G -21), the rear sonar's cans and down to the reverse lamp (H 52).
const ALL = [[-30, 412], [-95, 95], [40, 172]], CARBOX = [EXTENT[0], [-112, 112], [0, EXTENT[2][1]]];
const SCENES = {
  board: {body: false, aria: '보드 3D: UNO, 프로토 쉴드, 미니 브레드보드와 거기에 꽂히는 부품, 램프, 선', making: '보드 모델을 만드는 중 (3/3)',
    views: [['home', '전체', [-.8, .9, 1], ALL], ['board', '보드', [.05, -.45, 1], [[200, 342], [-36, 40], [86, 150]]],
      ['plan', '보드 위 (그림 방향)', [0, -.001, 1], [[200, 334], [-30, 34], [94, 140]]],
      ['front', '앞 띠', [.55, .3, 1], [[MK.front.g - 4, MK.front.g + 36], [-85, 85], [STRIPS.F.h - 22, STRIPS.F.h + 22]]],
      ['rear', '뒤 띠', [-.55, .3, 1], [[MK.rear.g - 36, MK.rear.g + 4], [-90, 90], [STRIPS.R.h - 27, STRIPS.R.h + 24]]]]},
  car: {body: true, aria: '차 3D 모델: 덮개, UNO와 미니 브레드보드, 덮개에 붙는 부품, 선', making: '차 모델을 만드는 중 (3/3)',
    views: [['home', '처음', [-1, .9, .75], CARBOX], ['front', '앞', [-1, 0, .2], CARBOX], ['rear', '뒤', [1, 0, .2], CARBOX],
      ['side', '옆', [0, 1, .12], CARBOX], ['top', '위', [.001, 0, 1], CARBOX]]},
};

// ---- one view per section ---------------------------------------------------------------------------
// The controls go where the section's .m3slot is.
// Stage buttons: id, label, the stage shown, and whether only what that stage adds or moves stays solid.
const STAGES = [['1', '1단계', 1, false], ['2', '2단계', 2, false], ['2hl', '2단계 회로 강조', 2, true]];
const BAR = (id, label, aria) => `<div class="m3bar" data-bar="${id}" role="group" aria-label="${aria}"><span>${label}</span></div>`;
const shell = S => '<div class="m3view"><div class="m3st"><p class="m3say">3D 보기는 이 부분에 오면 불러옵니다.</p>'
  + '<progress class="m3prog" max="3" value="0" hidden></progress><button type="button" class="m3go">3D 불러오기</button></div></div>'
  + '<div class="m3info" aria-live="polite"><p>부품이나 선을 누르면 여기에 이름과 꽂는 곳이 나옵니다.</p></div>'
  + BAR('stage', '단계', '단계') + BAR('view', '보기', '보는 방향') + (S.body ? BAR('body', '덮개', '덮개') : '')
  + '<div class="cvbar"><select class="m3fn" aria-label="기능 고르기" disabled><option value="">기능 고르기 (그 기능의 부품과 선만)</option></select>'
  + '<select class="m3pick" aria-label="부품 고르기" disabled><option value="">부품·선 고르기 (작은 것은 여기서)</option></select></div>';
const viewer = sec => {
  const S = SCENES[sec.dataset.scene], firstStage = sec.dataset.stageStart || '2';
  const q = c => sec.querySelector(c);
  q('.m3slot').replaceWith(document.createRange().createContextualFragment(shell(S)));
  const view = q('.m3view'), info = q('.m3info'), say = q('.m3say'), prog = q('.m3prog'), go = q('.m3go'), st = q('.m3st');
  const pickSel = q('.m3pick'), fnSel = q('.m3fn'), viewBar = q('[data-bar=view]'), bodyBar = q('[data-bar=body]'), stageBar = q('[data-bar=stage]');
  const button = (bar, attr, value, label, pressed) => {
    const b = Object.assign(document.createElement('button'), {type: 'button', textContent: label, disabled: true});
    b.dataset[attr] = value;
    if (pressed !== undefined) b.setAttribute('aria-pressed', pressed);
    bar.append(b);
    return b;
  };
  for (const [id, label] of S.views) button(viewBar, 'view', id, label);
  const fullBtn = button(viewBar, 'full', '1', '전체 화면', false);
  if (bodyBar) for (const [id, label] of [['solid', '보임'], ['glass', '반투명'], ['none', '숨김']]) button(bodyBar, 'body', id, label, id === 'glass');
  for (const [id, label] of STAGES) button(stageBar, 'stage', id, label, id === firstStage);
  const showInfo = key => {
    const d = key && describe(key);
    info.style.setProperty('--c', d?.col || 'var(--line)');
    info.replaceChildren(...(d ? d.ps : [line('부품이나 선을 누르면 여기에 이름과 꽂는 곳이 나옵니다.')]));
  };
  const step = (n, text) => { prog.hidden = false; prog.value = n; say.textContent = text; };
  let started = false;
  const fail = text => { st.classList.add('err'); prog.hidden = true; say.textContent = text; go.hidden = false; go.textContent = '다시 시도'; started = false; };
  const start = async () => {
    if (started) return;
    started = true; go.hidden = true; st.classList.remove('err');
    if (!hasGL()) { fail('이 브라우저나 기기에서는 3D(WebGL)를 쓸 수 없습니다. 위의 그림들로 봅니다.'); go.hidden = true; return; }
    try { await loadLibs(step); } catch (e) {
      fail('3D 라이브러리를 불러오지 못했습니다. 인터넷 연결(cdn.jsdelivr.net)을 확인하고 다시 시도합니다.');
      return;
    }
    step(2, S.making);
    try { build(sec, S, {view, st, pickSel, fnSel, showInfo, fullBtn, firstStage}); } catch (e) { console.error(e); fail('3D 보기를 만들지 못했습니다. 페이지를 새로 고친 뒤 다시 시도합니다.'); }
  };
  go.addEventListener('click', start);
  if ('IntersectionObserver' in window) {
    const io = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) { io.disconnect(); start(); } }, {rootMargin: '300px 0px'});
    io.observe(view);
  }
};

// ---- scene ---------------------------------------------------------------------------------------
const build = (sec, S, ui) => {
  const T = THREE, GC = 216;    // GC: G of the three.js origin, roughly mid-body
  const W = (g, y, h) => new T.Vector3(GC - g, h, -y);     // G/Y/H -> three.js (x forward, y up, z right)
  const Wv = p => W(...p);
  const Wd = ([g, y, h]) => new T.Vector3(-g, h, -y);           // a direction in the car frame -> three.js
  const scene = new T.Scene();
  const items = [];             // meshes that can be picked or faded, each with userData.k = [own id, ...related]
  // Meshes of one stage only (userData.stage 1 or 2): stage 2 adds parts and replaces the stage 1 items it moves.
  const stagedMeshes = [];
  let stageNow = 0;
  const staged = (n, f) => { const was = stageNow; stageNow = n; f(); stageNow = was; };
  const mats = new Map();
  const mat = (c, a = 1, metal = 0) => {
    const id = `${c}|${a}|${metal}`;
    if (!mats.has(id)) mats.set(id, new T.MeshStandardMaterial({color: c, roughness: metal ? .35 : .7, metalness: metal,
      transparent: a < 1, opacity: a, depthWrite: a === 1}));
    return mats.get(id);
  };
  const M = c => typeof c === 'string' ? mat(c) : c;
  const add = (geo, m, k, pos, quat) => {
    const o = new T.Mesh(geo, m);
    if (pos) o.position.copy(pos);
    if (quat) o.quaternion.copy(quat);
    if (k) { o.userData.k = [].concat(k); items.push(o); }
    if (stageNow) { o.userData.stage = stageNow; stagedMeshes.push(o); }
    scene.add(o);
    return o;
  };
  const lift = (p, dh) => [p[0], p[1], p[2] + dh];
  const along = (p, d, t) => p.map((v, i) => v + d[i] * t);
  // Box between G, Y and H ranges; mats may be one material or six (three.js face order +x -x +y -y +z -z).
  const slab = (g, y, h, c, k) => add(new T.BoxGeometry(Math.abs(g[1] - g[0]), h[1] - h[0], Math.abs(y[1] - y[0])),
    Array.isArray(c) ? c.map(M) : M(c), k, W((g[0] + g[1]) / 2, (y[0] + y[1]) / 2, (h[0] + h[1]) / 2));
  const orient = (p, q) => { const a = Wv(p), b = Wv(q), d = b.clone().sub(a); return [a.clone().add(b).multiplyScalar(.5), d.length(), new T.Quaternion().setFromUnitVectors(new T.Vector3(0, 1, 0), d.normalize())]; };
  // Cylinder (or partial cylinder) between two points; bar: square section between two points.
  const rod = (p, q, r, c, k, open) => { const [m, l, qt] = orient(p, q); return add(new T.CylinderGeometry(r, r, l, 20, 1, false, ...(open || [])), Array.isArray(c) ? c : M(c), k, m, qt); };
  const bar = (p, q, w, c, k) => { const [m, l, qt] = orient(p, q); return add(new T.BoxGeometry(w, l, w), M(c), k, m, qt); };
  const ball = (p, r, c, k) => add(new T.SphereGeometry(r, 16, 12), M(c), k, Wv(p));
  const legs = (pts, k, r = .25) => { for (let i = 1; i < pts.length; i++) rod(pts[i - 1], pts[i], r, steel, k); };
  const wires = [];
  const tube = (pts, c, k, r = .65, wire = true) => {
    const curve = new T.CatmullRomCurve3(pts.map(Wv), false, 'centripetal');
    if (!mats.has('w' + c)) mats.set('w' + c, new T.MeshStandardMaterial({color: c, roughness: .55}));
    const m = add(new T.TubeGeometry(curve, Math.max(12, Math.round(curve.getLength() / 3)), r, 8), mats.get('w' + c), k);
    if (wire) { wires.push(m); m.userData.link = true; }
    return m;
  };
  // Canvas texture drawn in mm: the canvas's top edge maps to the face's far side as seen in a plan view.
  const canvasTex = (wmm, hmm, ppm, draw) => {
    const cv = document.createElement('canvas');
    cv.width = Math.round(wmm * ppm); cv.height = Math.round(hmm * ppm);
    const x = cv.getContext('2d');
    x.scale(ppm, ppm);
    draw(x);
    const t = new T.CanvasTexture(cv);
    t.anisotropy = 4;
    return new T.MeshStandardMaterial({map: t, roughness: .8});
  };
  const steel = mat('#9aa0a6', 1, .5), gold = mat('#c9a24a', 1, .6), alu = mat('#c4c9cf', 1, .6), black = mat('#151515');

  // Body shell (car view only), cover v5: acrylic frame and LCD window cover, kerf-bent MDF skins. A flat part is its
  // outline extruded about its mid-plane; a skin strip is its drawn rings triangulated and moved onto the car's surface.
  const bodyParts = [];
  const edgeMats = {acrylic: new T.LineBasicMaterial({color: '#4f86a6', transparent: true}), mdf: new T.LineBasicMaterial({color: '#7a5a32', transparent: true})};
  const KIND = {acrylic3: 'acrylic', acrylic2: 'acrylic', mdf3: 'mdf'};
  const bodyMats = {acrylic: new T.MeshStandardMaterial({color: '#cfe8f4', roughness: .12, side: T.DoubleSide}),
    mdf: new T.MeshStandardMaterial({color: '#b98d55', roughness: .85, side: T.DoubleSide})};
  const v2 = r => r.map(([x, y]) => new T.Vector2(x, y));
  const skinGeo = p => {
    const geo = new T.BufferGeometry();
    geo.setAttribute('position', new T.Float32BufferAttribute([p.at, ...p.holesAt].flat().flatMap(q => Wv(q).toArray()), 3));
    geo.setIndex(T.ShapeUtils.triangulateShape(v2(p.outline), p.holes.map(v2)).flat());
    geo.computeVertexNormals();
    return geo;
  };
  if (S.body) {
    const circle = (x, y, r) => Array.from({length: 24}, (_, i) => [x + r * Math.cos(i * Math.PI / 12), y + r * Math.sin(i * Math.PI / 12)]);
    const bodyMesh = (geo, p) => {
      const kind = KIND[p.material];
      const m = add(geo, bodyMats[kind], ['part:' + p.id, 'body']);
      m.userData.body = true;
      const e = new T.LineSegments(new T.EdgesGeometry(geo), edgeMats[kind]);
      scene.add(e);
      bodyParts.push(m, e);
    };
    const panel = p => {
      const sh = new T.Shape(v2(p.outline)), t = THICK[p.material];
      const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
      // the rear face also gets the brake lamps' new holes, in the part's own drawing coordinates
      const extra = p.id === 'RP' ? NEW_HOLES.map(([, , y, h]) => { const d = [0, y, h].map((v, i) => v - p.o[i]); return circle(dot(d, p.u), dot(d, p.v), HOLE_R); }) : [];
      sh.holes = [...p.holes, ...extra].map(h => new T.Path(v2(h)));
      const geo = new T.ExtrudeGeometry(sh, {depth: t, bevelEnabled: false});
      geo.translate(0, 0, -t / 2);
      const u = Wd(p.u), v = Wd(p.v);
      geo.applyMatrix4(new T.Matrix4().makeBasis(u, v, u.clone().cross(v)).setPosition(Wv(p.o)));
      bodyMesh(geo, p);
    };
    const skin = p => bodyMesh(skinGeo(p), p);
    COVER.panels.forEach(panel);
    COVER.skins.forEach(skin);
    // Rings on the faces' outside: green = a hole to move or drill for a brake lamp, red = a hole no lamp can use.
    const ring = (f, y, h, c) => {
      const m = add(new T.RingGeometry(HOLE_R + .3, HOLE_R + 1.1, 24), new T.MeshBasicMaterial({color: c, side: T.DoubleSide}), null, W(face(f)(-3.05), y, h));
      m.rotation.y = Math.PI / 2;
      bodyParts.push(m);
    };
    NEW_HOLES.forEach(([, f, y, h]) => ring(f, y, h, '#1f9d55'));
    UNUSED_HOLES.forEach(([f, y, h]) => ring(f, y, h, '#d9363e'));
    for (const g of CAR.axle) for (const s of [1, -1]) {
      const y = s * CAR.wheelY, w = CAR.wheelW / 2;
      rod([g, y - w, CAR.wheelR], [g, y + w, CAR.wheelR], CAR.wheelR, '#2b2b2b');
      rod([g, y - w - .3, CAR.wheelR], [g, y + w + .3, CAR.wheelR], 21, '#b9bec6');
    }
    slab(CAR.battery.g, CAR.battery.y, CAR.battery.h, '#3d4654', 'battery');
  }
  const P = CAR.plate;
  slab(P.g, [-P.y, P.y], [PLATE - P.t, PLATE], mat('#cfe6f2', .45));
  slab(CAR.esc.g, CAR.esc.y, CAR.esc.h, '#2b2b2b', 'esc');
  for (let i = 0; i < 5; i++) slab([CAR.esc.g[0] + 4 + i * 8, CAR.esc.g[0] + 7 + i * 8], CAR.esc.y, [CAR.esc.h[1], CAR.esc.h[1] + 7], '#e8820c', 'esc');
  slab(CAR.servo.g, CAR.servo.y, CAR.servo.h, '#1b1b1b', 'steer');

  // ---- UNO R3 ----------------------------------------------------------------------------------
  const [ug0, ug1] = [UNO_G1 - UNO_L, UNO_G1], uy = [-UNO_W / 2, UNO_W / 2];
  const at = (x, y, h) => [...uno(x, y), h];                       // UNO mm -> G, Y, H
  const part = (x, y, l, w, h0, h1, c, k = 'uno') => slab([UNO_G1 - x - l / 2, UNO_G1 - x + l / 2], [UNO_W / 2 - y - w / 2, UNO_W / 2 - y + w / 2], [h0, h1], c, k);
  for (const [x, y] of HOLES_MM) rod(at(x, y, PLATE), at(x, y, UH), 2.5, mat('#c9a24a', 1, .5), 'uno');
  slab([ug0, ug1], uy, [UH, UH + 1.6], '#1f5fa8', 'uno');
  const UT = UH + 1.6;
  part(1.9, 15.7, 16.2, 12, UT, UT + 10.9, alu, 'usb');                 // USB-B jack, 6.2 past the edge [m]
  part(4.9, 44.1, 13.5, 9, UT, UT + 11, '#2b2b2b');                     // DC jack [m]
  // Parts under the shield, shapes and spots approximate [a].
  part(45, 41.4, 37, 10, UT, UT + 3, '#2b2b2b'); part(45, 41.4, 35.6, 7.6, UT + 3, UT + 6.5, '#1b1b1b');   // ATmega328P in its socket
  part(30, 31, 11, 4.6, UT, UT + 3.6, alu);                             // 16 MHz crystal
  part(20, 20, 5, 5, UT, UT + 1, '#1b1b1b');                            // USB chip
  part(11, 36, 6.5, 3.5, UT, UT + 1.6, '#1b1b1b'); part(11, 33.2, 3, 1.5, UT, UT + 1.6, alu);   // 5 V regulator and tab
  for (const x of [13, 19]) rod(at(x, 45, UT), at(x, 45, UT + 5.5), 3.15, '#3a3d42', 'uno');   // 47 uF caps
  part(8.5, 4.5, 6, 6, UT, UT + 3.5, '#2b2b2b'); rod(at(8.5, 4.5, UT + 3.5), at(8.5, 4.5, UT + 4.5), 1.8, '#c9302c', 'uno');   // reset button
  for (const [x, y] of [[64, 27], [16, 10]]) for (let i = 0; i < 6; i++) bar(at(x + (i % 2) * 2.54, y + (i >> 1) * 2.54 - 2.54, UT), at(x + (i % 2) * 2.54, y + (i >> 1) * 2.54 - 2.54, UT + 8), .64, gold, 'uno');   // ICSP headers
  // The UNO's own header sockets, whose pins the shield's stacking pins fill: they come up through the shield to solder
  // pads on the same lines. The shield's black female rows, where the jumpers go, are one pitch inside them.
  const sockHole = new T.InstancedMesh(new T.BoxGeometry(1, .3, 1), mat('#050505'), D.headers.reduce((n, [a, b]) => n + Math.round((b - a) * 10) + 1, 0) * 2);
  let si = 0;
  for (const [x0, x1, yPad, ySock] of D.headers) {
    const [ga, yp] = uno(x0 * IN, yPad * IN), [, ys] = uno(0, ySock * IN), gb = UNO_G1 - x1 * IN;
    slab([gb - 1.27, ga + 1.27], [yp - 1.27, yp + 1.27], [UT, UT + 8.5], '#151515', 'uno');
    slab([gb - 1.27, ga + 1.27], [ys - 1.27, ys + 1.27], [SH + 1.6, TOP], '#151515', 'uno');
    for (let x = x0; x <= x1 + 1e-6; x += .1) {
      const [g] = uno(x * IN, 0);
      sockHole.setMatrixAt(si++, new T.Matrix4().setPosition(W(g, yp, UT + 8.5)));
      sockHole.setMatrixAt(si++, new T.Matrix4().setPosition(W(g, ys, TOP)));
      bar([g, yp, UT + 6], [g, yp, SH + 1.6 + 1.5], .64, gold, 'uno');
    }
  }
  scene.add(sockHole);
  // ---- proto shield: board with its silkscreen, reset button and LED ------------------------------
  const label = (x, text, y0, up) => { x.save(); x.translate(...y0); x.rotate(-Math.PI / 2); x.textAlign = up ? 'left' : 'right'; x.fillText(text, 0, 0); x.restore(); };
  const silk = canvasTex(UNO_L, UNO_W, 14, x => {
    x.fillStyle = '#1f5fa8'; x.fillRect(0, 0, UNO_L, UNO_W);
    x.strokeStyle = '#e8eef6'; x.lineWidth = .3; x.strokeRect(1, 1, UNO_L - 2, UNO_W - 2);
    x.fillStyle = '#e8eef6'; x.font = '700 1.55px sans-serif'; x.textBaseline = 'middle';
    for (const [k, [sx, sy]] of Object.entries(D.sockets)) {
      const name = k.split('@')[0], top = sy < 1;
      label(x, name, [sx * IN, top ? sy * IN + 1.9 : sy * IN - 1.9], !top);    // just inside the female row
    }
    for (const [x0, x1, yPad] of D.headers) for (let px = x0; px <= x1 + 1e-6; px += .1) {   // stacking pins' solder pads
      x.beginPath(); x.arc(px * IN, yPad * IN, 1.15, 0, 7); x.fillStyle = '#c8ccd2'; x.fill();
      x.beginPath(); x.arc(px * IN, yPad * IN, .5, 0, 7); x.fillStyle = '#163f73'; x.fill();
    }
    for (const [hx, hy] of HOLES_MM) { x.beginPath(); x.arc(hx, hy, 1.8, 0, 7); x.fillStyle = '#d4b45a'; x.fill(); }
  });
  slab([ug0, ug1], uy, [SH, SH + 1.6], ['#1f5fa8', '#1f5fa8', silk, '#1f5fa8', '#1f5fa8', '#1f5fa8'], 'uno');
  part(66, 8, 6, 6, SH + 1.6, SH + 5, '#2b2b2b'); rod(at(66, 8, SH + 5), at(66, 8, SH + 6), 1.8, '#c9302c', 'uno');   // shield reset [a]
  part(66, 47, 1.6, .8, SH + 1.6, SH + 2.2, '#f05a5f');                 // shield power LED [a]
  // ---- mini breadboard ------------------------------------------------------------------------
  const cx = D.cols.map(v => v * IN), ry = Object.values(D.rows).map(v => v * IN);
  const bx0 = cx[0] - BB.mx, bx1 = cx[16] + BB.mx, by0 = ry[0] - BB.my, by1 = ry[9] + BB.my;
  const bbTex = canvasTex(bx1 - bx0, by1 - by0, 20, x => {
    x.fillStyle = '#f4f2ec'; x.fillRect(0, 0, bx1 - bx0, by1 - by0);
    x.fillStyle = '#e2ded4'; x.fillRect(0, (ry[4] + ry[5]) / 2 - by0 - 1, bx1 - bx0, 2);
    x.fillStyle = '#2b2925';
    for (const gx of cx) for (const gy of ry) x.fillRect(gx - bx0 - .55, gy - by0 - .55, 1.1, 1.1);
    x.fillStyle = '#7a756b'; x.font = '1.35px sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle';
    cx.forEach((gx, i) => { x.fillText(i + 1, gx - bx0, ry[0] - by0 - 2.4); x.fillText(i + 1, gx - bx0, ry[9] - by0 + 2.4); });
    [...'abcdefghij'].forEach((c, i) => { x.fillText(c, 1.4, ry[i] - by0); x.fillText(c, bx1 - bx0 - 1.4, ry[i] - by0); });
  });
  const [bg0] = uno(bx1, 0), [bg1] = uno(bx0, 0), [, byA] = uno(0, by0), [, byB] = uno(0, by1);
  slab([bg0, bg1], [byB, byA], [SH + 1.6, TOP], ['#f4f2ec', '#f4f2ec', bbTex, '#f4f2ec', '#f4f2ec', '#f4f2ec'], 'uno');

  // ---- parts on the breadboard -----------------------------------------------------------------
  const kOf = (own, key) => [own, ...tagsOf(key)];
  // Resistors lie flat (dia 2.4 x 6.3). The channel is 0.3 in (7.62 mm), so those across it fit between their holes.
  // A diagonal one crosses its straight neighbour in the same column, so it is lifted 2.5 mm higher.
  const RES_BODY = {d: 2.4, l: 6.3}, RES_FLAT = RES_BODY.d / 2 + .2, RES_CROSS = 2.5;
  const resistor = ([a, b, v]) => {
    const pa = hole(a), pb = hole(b), k = kOf({'330Ω': 'r330', '220Ω': 'r220', '10kΩ': 'r10k', '1kΩ': 'r1k', '2kΩ': 'r2k'}[v], `${a}-${b}`);
    const diagonal = a[0] !== b[0] && a.slice(1) !== b.slice(1), rise = RES_FLAT + (diagonal ? RES_CROSS : 0);
    const d = Wv(pb).sub(Wv(pa)), len = d.length(), u = d.normalize(), h = RES_BODY.l / 2, r = RES_BODY.d / 2;
    const pt = t => { const v3 = Wv(pa).addScaledVector(u, t).add(new T.Vector3(0, rise, 0)); return [GC - v3.x, -v3.z, v3.y]; };
    legs([pa, lift(pa, rise), pt(len / 2 - h - .2)], k); legs([pb, lift(pb, rise), pt(len / 2 + h + .2)], k);
    rod(pt(len / 2 - h), pt(len / 2 + h), r, '#e6cfa3', k);
    D.bands[v].forEach((c, i) => rod(pt(len / 2 - 2.2 + i * 1.2), pt(len / 2 - 1.6 + i * 1.2), r * 1.07, c, k));
    rod(pt(len / 2 + 1.7), pt(len / 2 + 2.3), r * 1.07, gold, k);
  };
  D.res.forEach(resistor);
  staged(2, () => D.stage2.res.forEach(resistor));
  // On-board jumpers: bent solid wire, bare ends in the holes.
  const link = ([a, b, kind]) => {
    const pa = hole(a), pb = hole(b), k = kOf(tagsOf(`${a}-${b}`)[0] || 'uno', `${a}-${b}`);
    tube([lift(pa, -2), lift(pa, 1.5), [(pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2, TOP + 4], lift(pb, 1.5), lift(pb, -2)], D.wire[kind], k, .55);
  };
  D.links.forEach(link);
  staged(2, () => D.stage2.links.forEach(link));
  // 100 uF: dia 8 x 11.5, black can, aluminium top, light stripe toward the - leg. Both legs are bent sideways so the can
  // stands left of j13/j14 (toward the low column numbers), half over the board's lower edge: standing in the holes or
  // lying down it would touch the jumpers around it. [shapes.py, real.py CAP_AT] Stage 2's 470 uF takes its holes and
  // place, drawn the same size: its can depends on the part bought. [a]
  const CP = D.cap, [capG, capY] = uno((D.cols[0] + (D.capAt[0] - 1) * .1) * IN, D.rows.j * IN + D.capAt[1]);
  const capacitor = own => {
    const cb = TOP + 1.4, cl = TOP + 1, cc = [capG, capY, cb], kc = kOf(own, 'cap');
    for (const [h, dg] of [['j13', CP.lead_gap / 2], ['j14', -CP.lead_gap / 2]]) {     // + leg on the rear side, - leg on the front side
      const ph = hole(h);
      legs([lift(ph, -2.5), [ph[0], ph[1], cl], [capG + dg, capY, cl], [capG + dg, capY, cb]], kc);
    }
    rod(cc, lift(cc, CP.h), CP.d / 2, '#26282c', kc);
    rod(lift(cc, CP.h), lift(cc, CP.h + .3), CP.d / 2, alu, kc);
    rod(lift(cc, .3), lift(cc, CP.h - .3), CP.d / 2 + .05, '#b9bec6', kc, [Math.PI / 2 - .5, 1]);
  };
  staged(1, () => capacitor('cap'));
  staged(2, () => capacitor('cap2'));
  // 16 mm B10K pot (KLS WH148-1A-2) lying on its back on the plate, shaft up: round brass case, bushing and knurled shaft
  // above it, the terminal block and its three flat pins sticking out horizontally toward the nose. Jumpers from a10, a12
  // and a14 end on the pins. [shapes.py POT]
  const PT = D.pot, kp = kOf('pot', 'pot'), pb = PLATE + FOAM, pTop = pb + PT.depth + PT.shaft_l;
  const pc = [POT_AT.g, POT_AT.y], at0 = h => [pc[0], pc[1], h], brass = mat('#c9a24a', 1, .5);
  slab([pc[0] - 9, pc[0] + 9], [pc[1] - 9, pc[1] + 9], [PLATE, pb], '#e8e4d8', kp);                      // foam tape
  rod(at0(pb), at0(pb + PT.depth), PT.case_d / 2, brass, kp);
  rod(at0(pb + PT.depth), at0(pb + PT.depth + PT.bushing_l), PT.bushing_d / 2, alu, kp);
  rod(at0(pb + PT.depth + PT.bushing_l), at0(pTop), PT.shaft_d / 2, mat('#b7bcc3', 1, .6), kp);
  for (let i = 0; i < 12; i++) {                                                                             // knurling
    const a = i * Math.PI / 6, kx = pc[0] + PT.shaft_d / 2 * Math.cos(a), ky = pc[1] + PT.shaft_d / 2 * Math.sin(a);
    bar([kx, ky, pTop - 9], [kx, ky, pTop - .2], .35, '#8a9098', kp);
  }
  slab([pc[0] - 2.4, pc[0] + 2.4], [pc[1] - .25, pc[1] + .25], [pTop - .1, pTop + .3], '#7f868f', kp);      // screwdriver slot
  const hp = pb + PT.depth - PT.pins_back;                                                                    // pin row height
  slab([pc[0] - PT.axis_to_shoulder, pc[0] - PT.case_d / 2 + 4], [pc[1] - PT.block_w / 2, pc[1] + PT.block_w / 2], [hp - 2, hp + 2], '#c8742a', kp);   // block 4 thick [a]
  for (const n of [1, 2, 3]) {
    const y = pc[1] + (n - 2) * PT.pin_pitch;
    slab([pc[0] - PT.axis_to_shoulder - PT.pin_l, pc[0] - PT.axis_to_shoulder], [y - PT.pin_w / 2, y + PT.pin_w / 2], [hp - PT.pin_t / 2, hp + PT.pin_t / 2], alu, kp);
  }
  // CdS under the roof: flat head with its face in the light hole (flush with the skin's inner surface, tilted with the
  // skin), red winding track on the face, two legs hanging down. [shapes.py]
  const kd = kOf('cds', 'cds'), headMat = mat('#c9a85a');
  const track = canvasTex(CDS.l, CDS.w, 40, x => {
    x.fillStyle = '#f3e2b0'; x.fillRect(0, 0, CDS.l, CDS.w);
    x.strokeStyle = '#b5452a'; x.lineWidth = .3; x.beginPath();
    [[1, 1], [4.1, 1], [4.1, 2.15], [1, 2.15], [1, 3.3], [4.1, 3.3]].forEach(([px, py], i) => i ? x.lineTo(px, py) : x.moveTo(px, py));
    x.stroke();
  });
  const head = new T.Group();
  head.position.copy(Wv(CDS_AT));
  head.quaternion.setFromUnitVectors(new T.Vector3(0, 1, 0), new T.Vector3(-CDS_N[0], CDS_N[2], -CDS_N[1]));
  const headBox = new T.Mesh(new T.BoxGeometry(CDS.l, CDS.t, CDS.w), [headMat, headMat, track, headMat, headMat, headMat]);
  headBox.position.set(0, -CDS.t / 2, 0);
  headBox.userData.k = kd;
  items.push(headBox);
  head.add(headBox);
  scene.add(head);
  for (const i of [0, 1]) legs([[CDS_BACK[0] + (i ? 1.27 : -1.27), CDS_BACK[1], CDS_BACK[2] + .5], [cdsLeg(i)[0], cdsLeg(i)[1], CDS_BACK[2]], cdsLeg(i)], kd);
  // the stand: one flat side faces -Y, toward the servo plugs, which it clears by more than 1 mm
  const standH = CDS_BACK[2] - .5 - PLATE, stand = new T.Mesh(new T.CylinderGeometry(CDS.side / Math.sqrt(3), CDS.side / Math.sqrt(3), standH, 3, 1, true), new T.MeshStandardMaterial({color: '#e9e2d0', roughness: .9, side: T.DoubleSide}));
  stand.rotation.y = Math.PI;
  stand.position.copy(Wv([CDS_BACK[0], CDS_BACK[1], PLATE + standH / 2]));
  stand.userData.k = kd;
  items.push(stand);
  scene.add(stand);

  // ---- GND rail strips, lamps, buzzer ------------------------------------------------------------
  const stripTex = canvasTex(RAIL.len, RAIL.w, 10, x => {      // the kit strip's holes (rail.py HOLES), symmetric about the middle
    const len = RAIL.len;
    x.fillStyle = '#f4f2ec'; x.fillRect(0, 0, len, RAIL.w);
    x.fillStyle = '#2f6fd6'; x.fillRect(1, .7, len - 2, .5);
    x.fillStyle = '#d9363e'; x.globalAlpha = .35; x.fillRect(1, RAIL.w - 1.2, len - 2, .5); x.globalAlpha = 1;
    x.fillStyle = '#2b2925';
    for (const h of D.rail.holes)
      for (const yy of [RAIL.w / 2 - 1.27, RAIL.w / 2 + 1.27]) x.fillRect(len / 2 - h - .5, yy - .5, 1, 1);
  });
  for (const p of Object.values(STRIPS)) {
    const g = face(p.f), k = ['rail' + p.f, ...STRIP_TAGS['rail' + p.f]];
    const faces = p.f === 'F' ? ['#f4f2ec', stripTex] : [stripTex, '#f4f2ec'];      // holes face into the car (+x is forward)
    staged(p.f === 'F' ? 1 : 0, () => slab([g(0), g(RAIL.t)], p.y, [p.h - p.w / 2, p.h + p.w / 2], [...faces, '#f4f2ec', '#f4f2ec', '#f4f2ec', '#f4f2ec'], k));
  }
  const lampMats = [];
  for (const l of LEDS) {
    const [j, f, y, H, col] = l, g = face(f), k = [j, ...tagsOf(j), '~gnd'];
    const lm = new T.MeshStandardMaterial({color: LAMP[col], roughness: .3, transparent: true, opacity: .92, emissive: LAMP[col], emissiveIntensity: .2});
    lampMats.push([lm, k]);
    const dome = LED.rimT - LED.len + LED.r;                  // depth of the dome's centre: outside the face
    ball([g(dome), y, H], LED.r, lm, k);
    rod([g(dome), y, H], [g(LED.rimT), y, H], LED.r, lm, k);
    rod([g(0), y, H], [g(LED.rimT), y, H], LED.rim, lm, k, [0, Math.PI * 1.85]);    // rim on the inner surface, flat on the - side
    const rowH = minusRow(f), away = RAIL.t + 2.5;
    legs([[g(LED.rimT), y + 1.27, H], lampAt(l)], k);                                      // long leg (+)
    const hy = D.rail[f][String(y)];                     // its strip hole (rail.py assign)
    staged(f === 'F' ? 1 : 0, () => legs(legReaches(l) ? [[g(LED.rimT), y - 1.27, H], [g(away), y - 1.27, H], [g(away), hy, rowH], [g(RAIL.t - 3), hy, rowH]]
      : [[g(LED.rimT), y - 1.27, H], lampMinus(l)], k));
    if (f === 'F') staged(2, () => legs([[g(LED.rimT), y - 1.27, H], lampMinus(l)], k));      // stage 2: a female jumper to the lowered strip                                    // short leg (-): bent into the strip, or straight for its jumper
  }
  // both legs come forward over the strip's top edge: the - one down into its hole, the + one down in front of the strip
  const stripTop = STRIPS.R.h + RAIL.w / 2, bz = [face('R')(BUZZ.r), BUZZ.y, stripTop + 2], kb = ['buzz', ...tagsOf('j15')];
  rod(bz, lift(bz, BUZZ.h), BUZZ.r, '#1b1b1b', kb);
  rod(lift(bz, BUZZ.h), lift(bz, BUZZ.h + .2), 2, '#3a3a3a', kb);
  legs([[face('R')(BUZZ.r - 2.5), BUZZ.y - 2, bz[2]], [face('R')(BUZZ.r - 2.5), BUZZ.y - 2, stripTop + 1], [face('R')(RAIL.t + 1.5), BUZZ.y - 2, stripTop + 1],
    [face('R')(RAIL.t + 1.5), D.rail.R.buzz, BUZZ_ROW], [face('R')(RAIL.t - 3), D.rail.R.buzz, BUZZ_ROW]], kb);
  legs([[face('R')(BUZZ.r + 2.5), BUZZ.y, bz[2]], [face('R')(BUZZ.r + 2.5), BUZZ.y, stripTop + 1], [buzzPlus()[0], BUZZ.y, stripTop + 1], buzzPlus()], kb);

  // ---- rear sonar in its clear holder, on its shelf ---------------------------------------------------
  const sg = SONAR.g, sh = SONAR.h, sb = PLATE + SHELF.t, mdf = '#b98a55';
  slab([SHELF.g0, sg], [-25.5, SHELF.notch.y], [PLATE, sb], mdf, 'sonar');
  slab([SHELF.g0, SHELF.notch.g0], [SHELF.notch.y, 25.5], [PLATE, sb], mdf, 'sonar');
  slab([sg - 15, sg], [SHELF.notch.y, 25.5], [PLATE, sb], mdf, 'sonar');
  slab([sg - 15, sg], [-25.5, 25.5], [sb, sb + 34], mat('#dcecf6', .35), 'sonar');
  slab([sg - 12.6, sg - 11], [-22.5, 22.5], [sh - 10, sh + 10], '#2c6fb5', 'sonar');
  slab([sg - 12.8, sg - 12.6], [-2, 2], [sh - 7, sh - 3], alu, 'sonar');       // crystal
  for (const y of [-13, 13]) {
    rod([sg - 11, y, sh], [sg + 1, y, sh], 8, '#c9ccd1', 'sonar');
    rod([sg + 1, y, sh], [sg + 1.2, y, sh], 6.6, '#3a3d42', 'sonar');
  }
  for (let i = 0; i < 4; i++) { const p = sonarPin(i); bar([p[0], p[1], sh + 10], p, .64, gold, 'sonar'); }
  // ---- LCD on its riser, face up under the roof window --------------------------------------------
  // From the riser up: the I2C board's side 11, the PCB 1.6, the bezel to the glass face [a].
  const lg = (LCD.g[0] + LCD.g[1]) / 2, lb = LCD.top, LD = {pack: 11, pcb: 1.6};
  slab([lg - LCD.foot[0] / 2, lg + LCD.foot[0] / 2], [-LCD.foot[1] / 2, LCD.foot[1] / 2], [PLATE, lb], '#c89f6a', 'lcd');
  slab([lg - 21, lg + 21], [-9.5, 9.5], [lb, lb + LD.pack], '#1b1b1b', 'lcd');
  rod([lg - 14, -5, lb + 3], [lg - 14, -5, lb + LD.pack + .2], 2.5, '#2f6fd6', 'lcd');
  for (let i = 0; i < 4; i++) { const p = lcdPin(i); bar([p[0] - 6, p[1], p[2]], p, .64, gold, 'lcd'); }
  slab(LCD.g, [-LCD.w / 2, LCD.w / 2], [lb + LD.pack, lb + LD.pack + LD.pcb], '#2e7d4f', 'lcd');
  slab([lg - 35.5, lg + 35.5], [-12, 12], [lb + LD.pack + LD.pcb, LCD.glass - .2], '#1b1b1b', 'lcd');
  const screen = canvasTex(64, 14, 10, x => {   // the idle face from face.cpp
    x.fillStyle = '#2a5bc4'; x.fillRect(0, 0, 64, 14);
    x.fillStyle = '#e8f0ff'; x.font = '700 5.6px monospace'; x.textBaseline = 'middle';
    ['  ( o )  ( o )  ', '       __       '].forEach((t, r) => [...t].forEach((ch, i) => x.fillText(ch, i * 4 + .6, 3.6 + r * 6.6)));
  });
  slab([lg - 32, lg + 32], [-7, 7], [LCD.glass - .2, LCD.glass], ['#2a5bc4', '#2a5bc4', screen, '#2a5bc4', '#2a5bc4', '#2a5bc4'], 'lcd');
  // ---- SG90 wiper outside the windscreen, next to the slot of K5R, its arm sweeping the LCDW cover ----------
  // Body frame: x along the slope (+G), y the skin's outward normal. The cable leaves the body's rear end and goes in
  // through the slot. The arm turns in a plane parallel to the skin and is drawn aimed at the window's centre; its blade
  // hangs to just above the cover [a].
  const SLOT = MK.wiperSlot, slotN = Wd(SLOT.normal).normalize();
  const inSkin = d => d.clone().addScaledVector(slotN, -d.dot(slotN)).normalize();
  const toCentre = inSkin(Wd([0, -Math.sign(SLOT.at[1]), 0])), slope = inSkin(Wd([1, 0, 0]));       // toCentre: across the skin toward the centre line
  const slotOuter = Wv(SLOT.at).addScaledVector(slotN, THICK.mdf3);
  const frame = (x, y, pos) => { const g = new T.Group(); g.position.copy(pos); g.setRotationFromMatrix(new T.Matrix4().makeBasis(x, y, x.clone().cross(y))); scene.add(g); return g; };
  const svm = (g, geo, c, x, y, z = 0) => { const m = new T.Mesh(geo, M(c)); m.position.set(x, y, z); m.userData.k = ['wiper']; items.push(m); g.add(m); return m; };
  const sv = frame(slope, slotN, slotOuter.clone().addScaledVector(toCentre, -9.1).addScaledVector(slope, -8));
  // The case stands on the skins' outer surface: lifted along the slot normal until no point of its base is inside a skin.
  // Skins are drawn on their mid-surface, so their outer surface is half a skin above it.
  const toSkin = new T.Raycaster(), skinMeshes = COVER.skins.map(p => new T.Mesh(skinGeo(p), new T.MeshBasicMaterial({side: T.DoubleSide})));
  const skinAbove = p => {
    toSkin.set(p.clone().addScaledVector(slotN, 40), slotN.clone().negate());
    const hit = toSkin.intersectObjects(skinMeshes)[0];
    return hit ? 40 - hit.distance + THICK.mdf3 / 2 : 0;
  };
  sv.updateMatrixWorld(true);
  const seat = Math.max(0, ...Array.from({length: 11}, (_, i) => -11.5 + 2.3 * i)
    .flatMap(x => [-6.1, -3.05, 0, 3.05, 6.1].map(z => skinAbove(sv.localToWorld(new T.Vector3(x, 0, z))))));
  sv.position.addScaledVector(slotN, seat);
  svm(sv, new T.BoxGeometry(23, 22.5, 12.2), '#2f6fd6', 0, 11.25);
  svm(sv, new T.BoxGeometry(32, 2.5, 12.2), '#4a7fd0', 0, 16);
  svm(sv, new T.CylinderGeometry(2.5, 2.5, 5, 16), '#e8e6e0', -5.5, 25);
  sv.updateMatrixWorld(true);
  const pivot = sv.localToWorld(new T.Vector3(-5.5, 27.5, 0));
  const arm = frame(inSkin(Wv(MK.lcdWindow.at).sub(pivot)).negate(), slotN, pivot);     // aimed at the window's centre
  svm(arm, new T.BoxGeometry(60, 1.5, 3), '#151515', -35, 0);
  const hang = 24.9 + seat;      // the blade's lower edge stays 2.6 over the slot's outer surface level, just above the cover [a]
  svm(arm, new T.BoxGeometry(1.5, hang, 3), '#151515', -62, -hang / 2);
  svm(arm, new T.BoxGeometry(40, 1.2, 2.5), '#151515', -45, .6 - hang);
  scene.updateMatrixWorld(true);
  const svOut = (() => { const v = sv.localToWorld(new T.Vector3(11.5, 2, 0)); return [GC - v.x, -v.z, v.y]; })();   // cable leaves the case
  // ---- servo-type plugs on the plate, and the cables to them --------------------------------------
  const cables = {esc: [[CAR.esc.g[0], 35, 30], [262, 34, 84], [248, 10, PLATE + 2]],
    steer: [[CAR.servo.g[1], -10, 55], [120, -33, 72], [150, -33, PLATE + 3], [PLUG_G - 25, -16, PLATE + 2]],
    wiper: [svOut, SLOT.at.map((v, i) => v + SLOT.normal[i] * 6), SLOT.at, [160, -27, 112], [PLUG_G - 25, -25, PLATE + 3]]};
  for (const [p, {y, c}] of Object.entries(PLUGS)) {
    slab([PLUG_G - 14, PLUG_G], [y - 3.8, y + 3.8], [PLATE, PLATE + 2.5], '#1b1b1b', p);
    for (let i = 0; i < 3; i++) {
      const e = plugPin(p, i), back = [PLUG_G - 14, e[1], e[2]];
      tube([...cables[p].map(q => [q[0], q[1] + (1 - i) * 1.1, q[2]]), [back[0] - 6, back[1], back[2]], back], c[i], p, .55);
    }
  }
  // ---- USB cable -------------------------------------------------------------------------------
  const usb = at(-6.2, 15.7, UT + 5.45);
  // Straight out of the boot, then down in front of the rear strip as soon as the plate ends, through the shelf's notch,
  // back under the strip and out of the opening's lower part, to the floor behind the car.
  // Stage 2 drives over Bluetooth on the AA pack: the USB cable is in only for uploads, so the stage 2 view leaves it out.
  staged(1, () => slab([usb[0], usb[0] + USB.plug], [usb[1] - 7.5, usb[1] + 7.5], [usb[2] - 5.5, usb[2] + 5.5], '#3b4452', 'usb'));
  const boot = usb[0] + USB.plug + USB.boot, drop = face('R')(RAIL.t) - USB.r - .2, R = drop - boot;
  const low = STRIPS.R.h - STRIPS.R.w / 2 - USB.r - .2 - R;          // the second bend, as wide, clears the strip's bottom
  const arc = (g0, h0, a0, a1) => [0, 1, 2, 3].map(i => { const a = a0 + (a1 - a0) * i / 3; return [g0 + R * Math.sin(a), usb[1], h0 + R * Math.cos(a)]; });
  staged(1, () => tube([[usb[0] + USB.plug, usb[1], usb[2]], ...arc(boot, usb[2] - R, 0, Math.PI / 2), ...arc(drop + R, low + R, -Math.PI / 2, -Math.PI),
    [MK.rear.g + 40, usb[1], low - 3], [MK.rear.g + 90, usb[1], USB.r]], '#3b4452', ['usb'], USB.r));

  // ---- wires --------------------------------------------------------------------------------------
  // Plug ends: a male pin with its housing standing out of a hole or socket, or a female housing pushed over
  // a pin's tip. Both return where the wire leaves and its direction.
  const end = (e, k) => {
    const link = m => { m.userData.link = true; };
    if (e.male) {
      link(bar(e.male, along(e.male, e.d, 2.5), .64, gold, k));
      link(bar(along(e.male, e.d, 2), along(e.male, e.d, 2 + HOUSING), 2.54, black, k));
      return [along(e.male, e.d, 2 + HOUSING), e.d];
    }
    link(bar(along(e.female, e.d, -5), along(e.female, e.d, HOUSING - 5), 2.54, black, k));
    return [along(e.female, e.d, HOUSING - 5), e.d];
  };
  const wire = (a, b, c, k, route) => {
    const [s, sd] = end(a, k), [e, ed] = end(b, k);
    const mid = route ? route(s, e) : [[(s[0] + e[0]) / 2, (s[1] + e[1]) / 2, Math.max(s[2], e[2]) + 8]];
    tube([s, along(s, sd, LEAD), ...mid, along(e, ed, LEAD), e], c, k);
  };
  const byNum = Object.fromEntries(Object.entries(D.wires).map(([h, n]) => [n, h]));
  for (const [s, [n, c]] of Object.entries(D.fromBoard)) wire(male(sock(s)), male(hole(byNum[n])), c, ['w' + n, ...tagsOf(byNum[n])]);
  // The stage 1 wires that stage 2 moves (bb2.py) are stage 1 only; their stage 2 ends are drawn with the stage 2 parts.
  const movedBy2 = new Set([...Object.values(D.stage2.moved), ...D.stage2.drop, 'GND@1.7']);
  for (const [h, [to, parts, route]] of Object.entries(HOLE_TO)) staged(movedBy2.has(h) ? 1 : 0, () => wire(male(hole(h)), to, D.wire[D.holes[h][0]], ['w' + D.wires[h], ...tagsOf(h), ...parts], route));
  for (const [s, [to, p, route]] of Object.entries(SOCK_TO)) staged(movedBy2.has(s) ? 1 : 0, () => wire(male(sock(s)), to, D.direct[s][1], [p, ...(STRIP_TAGS[p] || [p])], route));
  wire(female(sonarPin(3), UP), male(railRow('R', D.rail.R.sonar), into('R')), D.wire.gnd, ['sonar', 'gnd', '~sonar'], via([386, -2, 126], [386, 20, 121], [386, 45, 110], [386, 68, 96]));
  // A lamp whose short leg cannot reach its strip: a female jumper from the leg up to its hole (rail.py assign).
  for (const l of LEDS.filter(l => !legReaches(l))) {
    const [j, f, y] = l;
    wire(female(lampMinus(l), into(f)), male(railRow(f, D.rail[f][String(y)]), into(f)), D.wire.gnd, [j, ...tagsOf(j), 'rail' + f, '~gnd'],
      via([face(f)(RAIL.t + 22), y + 1, (lampMinus(l)[2] + minusRow(f)) / 2]));
  }

  // ---- stage 2 parts (design/scripts/parts2.py, bb2.py): places [p] proposed on this page, sizes [b] or [m] ----------
  // The front strip moves down under the sonar holes [b] and the four front lamps reach it by female jumpers; the front
  // sonar hangs pins down behind its holes (pins up would hit the camera above); the power bank and the AA pack on it lie
  // on the plate's front end, the camera cable's plug at the bank's rear; the HC-06 lies in front of the UNO.
  function stage2() {
    const F = face('F'), S2 = D.stage2, gnd = D.wire.gnd;
    const STRIP2 = {h: 55.5, w: 9}, row2 = STRIP2.h + RAIL.pitch / 2;           // H 51-60 [b]
    slab([F(0), F(RAIL.t)], [-RAIL.len / 2, RAIL.len / 2], [STRIP2.h - STRIP2.w / 2, STRIP2.h + STRIP2.w / 2],
      ['#f4f2ec', stripTex, '#f4f2ec', '#f4f2ec', '#f4f2ec', '#f4f2ec'], ['railF', ...STRIP_TAGS.railF]);
    const rail2 = y => [F(RAIL.t), y, row2];
    for (const l of LEDS.filter(l => l[1] === 'F')) {
      const [j, , y, h] = l;
      wire(female(lampMinus(l), into('F')), male(rail2(y - 4), into('F')), gnd, [j, ...tagsOf(j), 'railF', '~gnd'], via([F(RAIL.t + 22), y - 2, (h + row2) / 2]));
    }
    // front sonar 45 x 20 [m]: PCB 10 behind the face, cans through the 16.5 holes at H 69.1, Y +-13 [b]
    const SF = {d: 10, h: 69.1};
    slab([F(SF.d), F(SF.d + 1.6)], [-22.5, 22.5], [SF.h - 10, SF.h + 10], '#2c6fb5', 'sonarF');
    for (const y of [-13, 13]) {
      rod([F(SF.d), y, SF.h], [F(-3), y, SF.h], 8, '#c9ccd1', 'sonarF');
      rod([F(-3), y, SF.h], [F(-3.2), y, SF.h], 6.6, '#3a3d42', 'sonarF');
    }
    const sfPin = i => [F(SF.d + .8), 3.81 - 2.54 * i, SF.h - 16];        // VCC, Trig, Echo, Gnd; tips down
    for (let i = 0; i < 4; i++) { const p = sfPin(i); bar([p[0], p[1], SF.h - 10], p, .64, gold, 'sonarF'); }
    // ESP32-CAM 27 x 40.5 [m] lying sideways, lens in the 10 mm hole at H 84.8 [b]; its pins point back
    const CAM = {d: 16, h: 84.8, y: 20.25, hh: 13.5};
    slab([F(CAM.d), F(CAM.d + 1.6)], [-CAM.y, CAM.y], [CAM.h - CAM.hh, CAM.h + CAM.hh], '#2b2b2b', 'cam');
    slab([F(10), F(CAM.d)], [-4.25, 4.25], [CAM.h - 4.25, CAM.h + 4.25], '#3a3a3a', 'cam');
    rod([F(10), 0, CAM.h], [F(1), 0, CAM.h], 4, '#111', 'cam');
    const camPin = i => [F(CAM.d + 1.6) + 6, CAM.y - 2.5 - 2.54 * i, CAM.h - CAM.hh + 1.5];   // 5V, GND, ...
    for (let i = 0; i < 8; i++) for (const dh of [0, CAM.hh * 2 - 3]) { const p = camPin(i); bar([F(CAM.d + 1.6), p[1], p[2] + dh], [p[0], p[1], p[2] + dh], .64, gold, 'cam'); }
    // power bank 138 x 68 x 10 [m] on the plate, clear of the camera and the LCD riser, and the AA x 6 holder 93 x 58 x 16 [m]
    // on it, where the bonnet is high enough: stacked the other way round the bank's front corner reaches the bonnet
    slab([-2, 136], [-18, 50], [PLATE, PLATE + 10], '#d8dbe0', 'bank');
    slab([40, 133], [-10, 48], [PLATE + 10, PLATE + 26], '#262626', 'aa');
    slab([136, 150], [24, 36], [PLATE + 2, PLATE + 8], '#3b4452', 'bank');       // USB-TTL cable's USB-A plug
    for (const [i, c] of [[0, '#d9363e'], [1, '#1b1b1b']]) {
      const [p, d] = end(female(camPin(i), FWD), 'bank');
      tube([p, along(p, d, LEAD), [20, 56 + i, 80], [60, 56 + i, PLATE + 14], [140, 56 + i, PLATE + 14], [154, 30, PLATE + 5], [150, 30, PLATE + 5]], c, 'bank');
    }
    // the AA plug in the UNO's round power jack, its lead along the plate's right edge to the holder
    const dc = [UNO_G1 + 1, UNO_W / 2 - 44.1, UH + 1.6 + 5.5];
    rod(dc, [dc[0] + 14, dc[1], dc[2]], 4.5, '#1b1b1b', 'aa');
    tube([[dc[0] + 14, dc[1], dc[2]], [dc[0] + 26, dc[1] - 6, dc[2] - 4], [UNO_G1 - 20, -33, PLATE + 6], [150, -33, PLATE + 14], [134, -5, PLATE + 18]], '#1b1b1b', 'aa', 1.2, false);
    // HC-06 37 x 16 x 8 [b] on its carrier, pins toward the UNO
    slab([180, 217], [-6, 10], [PLATE, PLATE + 3.5], '#2c6fb5', 'hc06');
    slab([182, 209], [-4.5, 8.5], [PLATE + 3.5, PLATE + 6], '#1f4f8a', 'hc06');
    const hcPin = i => [222, 5.81 - 2.54 * i, PLATE + 2];                     // VCC, GND, TXD, RXD; tips toward the UNO
    for (let i = 0; i < 4; i++) { const p = hcPin(i); bar([217, p[1], p[2]], p, .64, gold, 'hc06'); }
    // TCRT5000 32 x 14 x 12 [b] 3 mm from the left rear wheel's inner face, above the axle, on an L bracket under the plate [p]
    const wheelIn = CAR.wheelY - CAR.wheelW / 2;
    slab([320, 352], [wheelIn - 18, wheelIn - 6], [45, 59], '#1f5f8a', 'tcrt');
    slab([330, 342], [wheelIn - 6, wheelIn - 3], [48, 56], '#1b1b1b', 'tcrt');
    slab([322, 350], [wheelIn - 21, wheelIn - 18], [45, PLATE - 3], '#b98a55', 'tcrt');
    slab([322, 350], [26, wheelIn - 18], [PLATE - 6, PLATE - 3], '#b98a55', 'tcrt');
    const tcPin = i => [331 + 2.54 * i, wheelIn - 12, 65];                     // VCC, GND, D0, A0; tips up
    for (let i = 0; i < 4; i++) { const p = tcPin(i); bar([p[0], p[1], 59], p, .64, gold, 'tcrt'); }
    // BX100 40 x 25 x 11 [b] inside the clear left side panel, display out; its lead from the LiPo's balance plug
    slab([200, 240], [72, 83], [95, 120], '#1b1b1b', 'bx100');
    slab([208, 232], [83, 83.4], [100, 112], '#ff4d4d', 'bx100');
    tube([[240, 20, 37], [246, 40, 60], [236, 70, 90], [220, 77, 95]], '#d9363e', 'bx100', .9, false);

    // wires: the moved ends of stage 1 wires, the new numbered wires, and the parts wired straight to a socket
    const sideF = i => () => [[UNO_G1 - UNO_L, lane(i, -20), OVER], [250, lane(i, -20), 100], [175, lane(i, -20), PLATE + 4], [30, lane(i, -20), PLATE + 4], [F(30), lane(i, -20), 40]];
    const toPart = (dh = 20) => (s, e) => [[(s[0] + e[0]) / 2, (s[1] + e[1]) / 2, Math.max(s[2], e[2]) + dh]];
    const HOLE2 = {
      b16: [female(sonarPin(0), UP), 'sonar', via([360, 4, 127], [386, 4, 127])], b13: [female(sonarPin(1), UP), 'sonar', via([360, 1.5, 126], [386, 1.5, 126])],
      h16: [female(lcdPin(0), FWD), 'lcd', lcdVia(10, 4)],
      c16: [female(sfPin(0), DOWN), 'sonarF', sideF(5)], c13: [female(sfPin(1), DOWN), 'sonarF', sideF(6)],
      d16: [female(hcPin(0), FWD), 'hc06', toPart()], i16: [female(hcPin(1), FWD), 'hc06', toPart()], a17: [female(hcPin(3), FWD), 'hc06', toPart()],
      e16: [female(tcPin(0), UP), 'tcrt', toPart(10)], j16: [female(tcPin(1), UP), 'tcrt', toPart(10)],
    };
    for (const [h, [to, p, route]] of Object.entries(HOLE2)) wire(male(hole(h)), to, D.wire[S2.holes[h][0]], [wireKey2(h), p], route);
    for (const [s, [n, c]] of Object.entries(S2.fromBoard)) wire(male(sock(s)), male(hole(Object.keys(S2.wires).find(h => S2.wires[h] === n))), c, ['w' + n]);
    const SOCK2 = {D0: [female(hcPin(2), FWD), 'hc06', toPart()], D2: [female(tcPin(2), UP), 'tcrt', toPart(10)], D12: [female(sfPin(2), DOWN), 'sonarF', sideF(7)]};
    for (const [s, [to, p, route]] of Object.entries(SOCK2)) wire(male(sock(s)), to, S2.direct[s][1], [p], route);
    wire(male(sock('GND@1.7')), male(rail2(D.rail.F.gnd), into('F')), D.direct['GND@1.7'][1], ['railF', ...STRIP_TAGS.railF], sideF(4));
    wire(female(sfPin(3), DOWN), male(rail2(-6), into('F')), gnd, ['sonarF', 'railF'], via([F(RAIL.t + 6), -6, 40]));
  }
  staged(2, stage2);

  // ---- renderer, camera, controls -----------------------------------------------------------------
  scene.add(new T.HemisphereLight('#ffffff', '#8a8f96', .85));
  const sun = new T.DirectionalLight('#ffffff', .65);
  sun.position.copy(W(-200, 300, 600));
  scene.add(sun);
  const renderer = new T.WebGLRenderer({antialias: true, alpha: true});
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  const cv = renderer.domElement;
  cv.setAttribute('role', 'img');
  cv.setAttribute('aria-label', S.aria);
  const camera = new T.PerspectiveCamera(35, 1, 2, 6000);
  const ctl = new T.OrbitControls(camera, cv);
  ctl.minDistance = 15; ctl.maxDistance = 2500;
  let grid = null, box = null, selected = '';
  const render = () => renderer.render(scene, camera);
  const VIEWS = Object.fromEntries(S.views.map(([id, , dir, b]) => [id, [dir, b]]));
  const setView = name => {
    const [[g, y, h], [bg, by, bh]] = VIEWS[name], dir = new T.Vector3(-g, h, -y).normalize();
    const target = W((bg[0] + bg[1]) / 2, (by[0] + by[1]) / 2, (bh[0] + bh[1]) / 2);
    const corners = bg.flatMap(gg => by.flatMap(yy => bh.map(hh => W(gg, yy, hh).sub(target))));
    const tv = Math.tan(T.MathUtils.degToRad(camera.fov) / 2), th = tv * camera.aspect;
    const right = new T.Vector3(0, 1, 0).cross(dir).normalize(), upv = dir.clone().cross(right);
    // Closest distance at which every corner lies inside the view frustum.
    const dist = Math.max(...corners.map(c => c.dot(dir) + Math.max(Math.abs(c.dot(right)) / th, Math.abs(c.dot(upv)) / tv)));
    ctl.target.copy(target);
    camera.position.copy(target).addScaledVector(dir, dist * 1.03);
    ctl.update();
    render();
  };
  const resize = () => {
    const w = ui.view.clientWidth, h = ui.view.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    render();
  };
  // Theme: the canvas is transparent over the section's card colour; grid and selection box follow the ink.
  const probe = document.createElement('span');
  probe.hidden = true; sec.append(probe);
  const cssColour = v => { probe.style.color = `var(${v})`; return getComputedStyle(probe).color; };
  const theme = () => {
    if (grid) scene.remove(grid);
    grid = new T.GridHelper(600, 24, cssColour('--mute'), cssColour('--line'));
    grid.position.copy(W(216, 0, 0));
    scene.add(grid);
    if (box) box.material.color.set(cssColour('--ink'));
    render();
  };
  new MutationObserver(theme).observe(document.documentElement, {attributes: true, attributeFilter: ['data-theme']});
  matchMedia('(prefers-color-scheme: dark)').addEventListener?.('change', theme);

  // Selection: a part, a wire or a function. What belongs to it stays solid, everything else fades, a box
  // marks a part's body (not its wires and plugs), and the lamps it drives light up. With nothing selected all is
  // solid, or in a section that shows one stage what that stage adds or moves, the rest dimmed less than a fade.
  for (const m of items) m.userData.base = m.material;
  const FADE = .1, DIM = .25;
  const faint = new Map();
  const faintOf = (m, a) => {
    if (Array.isArray(m)) return m.map(x => faintOf(x, a));
    const id = `${m.uuid}|${a}`;
    if (!faint.has(id)) faint.set(id, Object.assign(m.clone(), {transparent: true, opacity: a, depthWrite: false}));
    return faint.get(id);
  };
  const related = (m, key) => m.userData.k.includes(key) || m.userData.k.includes('~' + key);
  let focus = 0;      // the stage whose items stay solid while nothing is selected, or 0 for all
  const lit = (m, key) => key ? related(m, key) : !focus || m.userData.stage === focus;
  const select = key => {
    selected = key || '';
    if (box) { scene.remove(box); box = null; }
    for (const m of items) if (!m.userData.body) m.material = lit(m, key) ? m.userData.base : faintOf(m.userData.base, key ? FADE : DIM);
    for (const [lm, k] of lampMats) lm.emissiveIntensity = key && (k[0] === key || k.includes(key)) ? 1.4 : .2;
    const bb = new T.Box3();
    if (INFO[key]) for (const m of items) if (m.userData.k[0] === key && !m.userData.link) bb.expandByObject(m, true);
    if (!bb.isEmpty()) { box = new T.Box3Helper(bb.expandByScalar(1.5), cssColour('--ink')); scene.add(box); }
    ui.pickSel.value = ui.pickSel.querySelector(`option[value="${selected}"]`) ? selected : '';
    ui.fnSel.value = ui.fnSel.querySelector(`option[value="${selected}"]`) ? selected : '';
    ui.showInfo(key);
    render();
  };
  // Tap or click (not a drag) picks the nearest visible item; the body counts only while it is opaque.
  const ray = new T.Raycaster(), down = {x: 0, y: 0, t: 0};
  cv.addEventListener('pointerdown', e => Object.assign(down, {x: e.clientX, y: e.clientY, t: e.timeStamp}));
  cv.addEventListener('pointerup', e => {
    if (Math.hypot(e.clientX - down.x, e.clientY - down.y) > 6 || e.timeStamp - down.t > 600) return;
    const r = cv.getBoundingClientRect();
    ray.setFromCamera(new T.Vector2((e.clientX - r.left) / r.width * 2 - 1, -(e.clientY - r.top) / r.height * 2 + 1), camera);
    const hit = ray.intersectObjects(items.filter(m => m.visible && (!m.userData.body || bodyMode === 'solid')), false)[0];
    select(hit ? hit.object.userData.k[0] : '');
  });
  let bodyMode = 'glass';
  const BODYMODE = {solid: [true, {acrylic: .3, mdf: 1}], glass: [true, {acrylic: .08, mdf: .16}], none: [false, {}]};
  const EDGE_ALPHA = {solid: {acrylic: .8, mdf: .25}, glass: {acrylic: .5, mdf: .08}, none: {}};
  const setBody = mode => {
    bodyMode = mode;
    const [vis, alpha] = BODYMODE[mode];
    for (const m of bodyParts) m.visible = vis;
    for (const [kind, a] of Object.entries(EDGE_ALPHA[mode])) edgeMats[kind].opacity = a;
    for (const [kind, a] of Object.entries(alpha)) {
      Object.assign(bodyMats[kind], {transparent: a < 1, opacity: a, depthWrite: a === 1});
      bodyMats[kind].needsUpdate = true;
    }
    for (const b of sec.querySelectorAll('[data-body]')) b.setAttribute('aria-pressed', b.dataset.body === mode);
    if (mode !== 'solid' && /^(body|part:)/.test(selected)) select('');
    render();
  };

  // Lists for keyboard users and for what is too small to tap on a phone; names come from the page.
  const built = new Set([...items.map(m => m.userData.k[0]), ...(S.body ? ['body'] : [])]);
  for (const key of Object.keys(INFO).filter(k => built.has(k))) {
    const d = describe(key);
    if (d) ui.pickSel.append(new Option(INFO[key].n ? INFO[key].o : d.t + (INFO[key].o || ''), key));
  }
  const usedFn = new Set(items.flatMap(m => m.userData.k.map(k => k.replace(/^~/, ''))));
  for (const f of document.querySelectorAll('#dcards article[data-id]'))
    if (usedFn.has(f.dataset.id)) ui.fnSel.append(new Option(own(f), f.dataset.id));

  // Stage: the meshes of the other stage are hidden, and so are the list entries only that stage has.
  const keyStage = new Map();
  for (const m of items) { const k = m.userData.k[0], st = m.userData.stage || 0; keyStage.set(k, keyStage.has(k) && keyStage.get(k) !== st ? 0 : st); }
  const inStage = (key, n) => (keyStage.get(key) || n) === n;
  const setStage = id => {
    const [, , n, only] = STAGES.find(s => s[0] === id);
    focus = only ? n : 0;
    for (const m of stagedMeshes) m.visible = m.userData.stage === n;
    for (const o of ui.pickSel.options) o.hidden = !inStage(o.value, n);
    for (const b of sec.querySelectorAll('[data-stage]')) b.setAttribute('aria-pressed', b.dataset.stage === id);
    select(selected && inStage(selected, n) ? selected : '');
  };
  ui.st.remove();
  ui.view.append(cv);
  for (const b of sec.querySelectorAll('.m3bar button, .m3pick, .m3fn')) b.disabled = false;
  // Full screen covers the window with the section in every browser, and asks for the real screen where the
  // browser allows it (not in a frame without permission, not on iPhone); leaving either way closes it.
  const setFull = on => {
    sec.classList.toggle('m3full', on);
    document.body.classList.toggle('m3lock', on);
    ui.fullBtn.textContent = on ? '전체 화면 닫기' : '전체 화면';
    ui.fullBtn.setAttribute('aria-pressed', on);
    if (on) sec.requestFullscreen?.().catch(() => {});
    else if (document.fullscreenElement === sec) document.exitFullscreen().catch(() => {});
  };
  document.addEventListener('fullscreenchange', () => { if (!document.fullscreenElement && sec.classList.contains('m3full')) setFull(false); });
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && sec.classList.contains('m3full')) setFull(false); });
  sec.addEventListener('click', e => {
    const b = e.target.closest('[data-view], [data-body], [data-full], [data-stage]');
    if (b?.dataset.view) setView(b.dataset.view);
    else if (b?.dataset.stage) setStage(b.dataset.stage);
    else if (b?.dataset.body) setBody(b.dataset.body);
    else if (b?.dataset.full) setFull(!sec.classList.contains('m3full'));
  });
  ui.pickSel.addEventListener('change', () => select(ui.pickSel.value));
  ui.fnSel.addEventListener('change', () => select(ui.fnSel.value));
  ctl.addEventListener('change', render);
  new ResizeObserver(resize).observe(ui.view);
  if (S.body) setBody('glass');
  setStage(ui.firstStage);
  theme();
  resize();
  setView(S.views[0][0]);
};

SECS.forEach(viewer);
}
}
