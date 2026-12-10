# Data for the page's 3D views, from the same plan and drawing the 2D figures use: breadboard holes, wire
# numbers and colours, resistors, on-board jumpers, function tags, the shield's sockets, and the real part sizes.
# Positions are in inches from the UNO's USB edge (x) and digital-header edge (y), as on the shield drawing.
import json
import sys

import bb2
import shapes
from bb import H, LINKS, POT_PINS, RES, TAG, WIRES
from rail import FRONT, HOLES, REAR, keyed
from real import BANDS, BOARD_AT, CAP_AT, DIRECT, FROM_BOARD, IN, MARGIN_MM, PAD, PITCH, ROWS, UNO_H, UNO_W, WIRE, X0, YS, from_board

# sockets: where jumpers plug in (the shield's female rows). headers: [first x, last x, y of the pad row where the
# UNO's own header pins come up through the shield, y of the socket row]; a new header body starts wherever the next
# pin is more than one pitch away.
sockets, headers = {}, []
for pins, _, ypad, ysock in ROWS:
    ypad, ysock = round(ypad, 4), round(ysock, 4)
    for name, x in pins:
        if name:
            sockets[f'{name}@{x:g}' if name == 'GND' else name] = [x, ysock]
        if headers and headers[-1][2] == ypad and x - headers[-1][1] < .11:
            headers[-1][1] = x
        else:
            headers.append([x, x, ypad, ysock])
data = {
    'uno': [UNO_W, UNO_H],
    'cols': [round((BOARD_AT[0] + X0 + n * PITCH) / IN, 4) for n in range(17)],
    'rows': {c: round((BOARD_AT[1] + PAD + y) / IN, 4) for c, y in YS.items()},
    'holes': H, 'wires': WIRES, 'res': RES, 'links': LINKS, 'wire': WIRE, 'bands': BANDS, 'tag': TAG,
    'sockets': sockets, 'headers': headers, 'fromBoard': FROM_BOARD, 'direct': DIRECT,
    'bb': [round(m, 3) for m in MARGIN_MM], 'capAt': CAP_AT, 'potPin': POT_PINS, 'pot': shapes.POT, 'cap': shapes.CAP,
    # Stage 2 (bb2.py): only what it adds or moves; the views show it in place of the stage 1 items it replaces.
    'stage2': {'holes': {h: bb2.H[h] for h in bb2.NEW if h in bb2.H}, 'wires': {h: bb2.WIRES[h] for h in bb2.NEW if h in bb2.WIRES},
               'res': [r for r in bb2.RES if f'{r[0]}-{r[1]}' in bb2.NEW], 'links': [k for k in bb2.LINKS if f'{k[0]}-{k[1]}' in bb2.NEW],
               'fromBoard': {s: v for s, v in from_board(bb2.H, bb2.WIRES).items() if s not in FROM_BOARD},
               'direct': bb2.DIRECT_ADD, 'drop': list(bb2.DIRECT_DROP), 'moved': bb2.MOVED},
    'rail': {'holes': HOLES, 'F': keyed(FRONT), 'R': keyed(REAR), 'h': {f: [s['bottom'], s['top']] for f, s in (('F', FRONT), ('R', REAR))}},
}
json.dump(data, open(sys.argv[1], 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
