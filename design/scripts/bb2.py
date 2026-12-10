# Stage 2 breadboard plan: the stage 1 plan in bb.py plus the holes, resistors, on-board jumpers and wires the
# stage 2 parts add, and the stage 1 wire ends that move to make room. Shared by the drawing scripts.
import bb

H = dict(bb.H)
NEW = set()          # holes, resistors ('a-b') and jumpers that stage 2 adds or changes


def h(hole, kind, text):
    H[hole] = (kind, text)
    NEW.add(hole)


# The 5V row (a-e 10) and the GND row (a-e 14) are full. One hole of each takes an on-board jumper to a new row, and
# the wire that was in it moves to that row, keeping its number.
h('c10', 'v5', '점퍼 → a16 (5V 둘째 줄)')
h('a16', 'v5', '점퍼 ← c10'); h('b16', 'v5', '뒤 초음파 VCC (c10에서 옮김)'); h('c16', 'v5', '앞 초음파 VCC')
h('d16', 'v5', 'HC-06 VCC'); h('e16', 'v5', 'TCRT5000 VCC')
h('d14', 'gnd', '점퍼 → g16 (GND 둘째 줄)')
h('f16', 'gnd', '2kΩ (d17에서)'); h('g16', 'gnd', '점퍼 ← d14'); h('h16', 'gnd', 'LCD GND (d14에서 옮김)')
h('i16', 'gnd', 'HC-06 GND'); h('j16', 'gnd', 'TCRT5000 GND')
# Both sonars share Trig on D8 (rc_car/settings.h), so D8 feeds a row and the rear sonar's Trig wire moves there.
h('a13', 'sen', 'UNO D8에서 오는 선'); h('b13', 'sen', '뒤 초음파 Trig (D8 소켓에서 옮김)'); h('c13', 'sen', '앞 초음파 Trig')
# The UNO's TX (D1) gives 5 V; the HC-06's RXD takes 3.3 V: 1k in series and 2k to GND give 5 x 2/3 = 3.3 V.
h('j17', 'pu', 'UNO D1에서 오는 선'); h('f17', 'pu', '1kΩ → e17')
h('e17', 'pu', '1kΩ (f17에서)'); h('d17', 'pu', '2kΩ → f16'); h('a17', 'pu', 'HC-06 RXD로 가는 선')
RES = bb.RES + [('f17', 'e17', '1kΩ'), ('d17', 'f16', '2kΩ')]
LINKS = bb.LINKS + [('c10', 'a16', 'v5'), ('d14', 'g16', 'gnd')]
# 'cap': the 470µF goes where the 100µF was (j13, j14).
NEW |= {'f17-e17', 'd17-f16', 'c10-a16', 'd14-g16', 'cap'}
MOVED = {'b16': 'c10', 'h16': 'd14'}      # stage 2 hole <- the stage 1 hole its wire comes from

# Wires that leave the board: stage 1's numbers stay; a moved wire keeps its number; new wires go on from 35 in row
# order, the a-e half first.
_added = sorted((x for x in NEW if x in H and x not in MOVED and bb._leaves(H[x][1])),
                key=lambda x: (x[0] not in 'abcde', int(x[1:]), x[0]))
WIRES = {x: n for x, n in bb.WIRES.items() if x not in MOVED.values()}
WIRES.update({new: bb.WIRES[old] for new, old in MOVED.items()})
WIRES.update({x: n for n, x in enumerate(_added, max(bb.WIRES.values()) + 1)})
ADDED = {x: WIRES[x] for x in _added}

# UNO sockets wired straight to a part in stage 2 (the rest as in real.py DIRECT; D8 now comes from a13).
DIRECT_ADD = {'D0': ('HC-06', '#7d4cc2'), 'D2': ('TCRT', '#2f6fd6'), 'D12': ('앞 Echo', '#2f6fd6')}
DIRECT_DROP = ('D8',)

# Function tags for the stage 2 check section, in the form of bb.TAG: a plain id marks the function's own item, '~id'
# a shared 5V/GND/servo-power item it relies on. Stage 1 items no stage 2 function uses stay untagged.
TAG2 = {}
def tag2(tokens, *keys):
    for k in keys:
        TAG2[k] = tokens
tag2('bt ~aa', 'd16', 'i16')
tag2('bt', 'a17', 'd17', 'e17', 'f17', 'j17', 'f16', 'f17-e17', 'd17-f16')
tag2('sonar', 'a13', 'b13', 'c13')
tag2('sonar ~aa', 'b16', 'c16')
tag2('tcrt ~aa', 'e16', 'j16')
tag2('aa ~bt ~sonar ~tcrt', 'b10', 'c10', 'a16', 'c10-a16')
tag2('aa ~bt ~tcrt', 'b14', 'd14', 'g16', 'd14-g16')
tag2('~aa', 'a10', 'd10', 'e10', 'a14', 'c14', 'h16')
tag2('cap', 'cap', 'j13', 'j14')
tag2('~cap', 'f13', 'g13', 'h13', 'e14', 'f14', 'g14', 'h14', 'i14', 'e14-f14')

# The same tags for the UNO sockets of the shield view in the stage 2 check section (by socket name); sockets no stage 2
# function uses stay untagged.
SOCKET_TAG2 = {'D0': 'bt', 'D1': 'bt', 'D2': 'tcrt', 'D8': 'sonar', 'D12': 'sonar',
               '5V': 'aa ~bt ~sonar ~tcrt', 'GND': 'aa ~bt ~sonar ~tcrt'}
