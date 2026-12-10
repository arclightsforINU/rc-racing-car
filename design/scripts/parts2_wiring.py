# Wiring drawings and procedures of the two stage 2 parts that have no UNO wiring: the ESP32-CAM (with its USB-TTL cable
# and power bank) and the BX100 battery alarm. parts2.py puts them in <template> elements of the stage 2 section;
# check.js copies them into the 2단계 점검 card of the part and module_pages.py into its page. Facts come from
# software/rc_cam/README.md and rc_cam.ino (log lines), the vendor photos (pin order) and the BX100 product page.
from parts import t, svg

CABLE = {'red': '#d9363e', 'black': '#151a22', 'green': '#1f9d55', 'white': '#ffffff', 'grey': '#c9ccd1', 'jumper': '#e8a317'}
HALO = '#8a94a3'            # drawn under every wire so a black or white wire shows on both themes


def wire(path, colour, dashed=False):
    dash = ' stroke-dasharray="7 6"' if dashed else ''
    return (f'<path d="{path}" fill="none" stroke="{HALO}" stroke-width="8" stroke-linecap="round"/>'
            f'<path d="{path}" fill="none" stroke="{CABLE[colour]}" stroke-width="4.5" stroke-linecap="round"{dash}/>')


def pad(x, y, colour=None):
    fill = CABLE[colour] if colour else '#c9a24a'
    ring = ' stroke="#ffffff" stroke-width="2.5"' if colour else ' stroke="#8a6d1f" stroke-width="1.5"'
    return f'<circle cx="{x}" cy="{y}" r="11" fill="{fill}"{ring}/>'


# ---- ESP32-CAM pin header: two rows of 8, AI-Thinker order, read from the vendor photo (board label order) ---------
# Seen from the front with the microSD slot on the left and the flash LED on the right.
CAM_TOP = ['3V3', 'IO16', 'IO0', 'GND', 'VCC', 'U0R', 'U0T', 'GND']
CAM_BOTTOM = ['5V', 'GND', 'IO12', 'IO13', 'IO15', 'IO14', 'IO2', 'IO4']
# (row, index): (wire colour, wire name); the IO0 pad and the GND next to it are joined by the upload jumper.
CAM_USED = {('top', 2): ('jumper', '점퍼'), ('top', 3): ('jumper', '점퍼'), ('top', 5): ('green', '초록'), ('top', 6): ('white', '흰'),
            ('bottom', 0): ('red', '빨강'), ('bottom', 1): ('black', '검정')}


def cam_pins():
    x0, step, ytop, ybot = 85, 70, 92, 212
    o = ['<rect x="20" y="62" width="600" height="180" rx="10" fill="#2b2b2b"/>',
         '<rect x="50" y="118" width="130" height="76" rx="4" fill="#4a4f57"/>' + t(115, 162, 'microSD 슬롯', 14, 'middle', 400, '#e0e0e0'),
         '<circle cx="560" cy="156" r="22" fill="#f1e68c"/>' + t(560, 200, '플래시 LED', 13, 'middle', 400, '#e0e0e0'),
         t(350, 162, 'ESP32-CAM', 18, 'middle', 700, '#ffffff')]
    o.append('<g data-f="cam">' + f'<line x1="{x0 + 2 * step}" y1="{ytop}" x2="{x0 + 3 * step}" y2="{ytop}" stroke="{CABLE["jumper"]}" stroke-width="9" stroke-linecap="round"/></g>')
    for row, names, y, label_y, wire_y in (('top', CAM_TOP, ytop, 50, 30), ('bottom', CAM_BOTTOM, ybot, 266, 288)):
        for i, name in enumerate(names):
            x = x0 + i * step
            used = CAM_USED.get((row, i))
            if used:
                o.append(f'<g data-f="cam">{pad(x, y, used[0])}' + t(x, label_y, name, 16, 'middle', 700)
                         + t(x, wire_y, used[1], 14, 'middle', 700, '#e8a317' if used[0] == 'jumper' else (CABLE[used[0]] if used[0] != 'white' else HALO)) + '</g>')
            else:
                o.append(f'<g data-f="~cam">{pad(x, y)}' + t(x, label_y, name, 15, 'middle', 400) + '</g>')
    # Two warnings, always solid: VCC is an output, and on some boards the corner pin printed GND next to U0T is GND/R (reset).
    o.append('<g data-f="cam">' + t(x0 + 4 * step, 14, '5V를 꽂으면 망가짐', 12, 'middle', 700, '#d9363e')
             + t(x0 + 7 * step, 14, 'GND/R? 쓰지 않음', 12, 'middle', 700, '#e8820c') + '</g>')
    return svg(640, 310, 'ESP32-CAM 핀 두 줄: 위 3V3 IO16 IO0 GND VCC U0R U0T GND, 아래 5V GND IO12 IO13 IO15 IO14 IO2 IO4. 쓰는 핀만 진하게',
               ''.join(o))


# ---- the two connections: upload (laptop) and run (power bank) ------------------------------------------------------
def connection(mode):
    upload = mode == 'upload'
    o = []
    source = '노트북' if upload else '보조배터리'
    o.append('<rect x="8" y="100" width="104" height="100" rx="8" fill="#d8dbe0"/>' + t(60, 142, source, 15, 'middle', 700, '#151a22')
             + t(60, 164, 'USB 단자' if upload else 'USB-A 출력', 12, 'middle', 400, '#444'))
    o.append('<rect x="112" y="136" width="30" height="28" rx="3" fill="#555"/>')
    o.append('<rect x="142" y="108" width="100" height="84" rx="10" fill="#2c6fb5"/>' + t(192, 146, 'USB-TTL', 14, 'middle', 700, '#fff')
             + t(192, 166, '케이블', 14, 'middle', 700, '#fff'))
    exits = {'red': 124, 'black': 140, 'green': 158, 'white': 176}
    pins = {'red': ('5V', 52), 'black': ('GND', 100), 'green': ('U0R', 148), 'white': ('U0T', 196)}
    for colour, (name, y) in pins.items():
        used = upload or colour in ('red', 'black')
        o.append(f'<g data-f="cam">' if used else '<g data-f="~cam">')
        if used:
            o.append(wire(f'M242 {exits[colour]} C310 {exits[colour]}, 300 {y}, 372 {y}', colour))
            o.append(f'<rect x="372" y="{y - 17}" width="80" height="34" rx="6" fill="#2b2b2b" stroke="{HALO}" stroke-width="1.5"/>'
                     + t(412, y + 6, name, 16, 'middle', 700, '#ffffff'))
        else:
            o.append(wire(f'M242 {exits[colour]} C290 {exits[colour]}, 290 {y}, 316 {y}', colour, dashed=True))
            o.append(f'<rect x="316" y="{y - 12}" width="26" height="24" rx="4" fill="{HALO}"/>' + t(352, y + 5, '비움 (끝을 테이프로)', 13))
        o.append('</g>')
    if upload:
        o.append('<g data-f="cam">' + f'<rect x="372" y="236" width="80" height="34" rx="6" fill="#2b2b2b" stroke="{HALO}" stroke-width="1.5"/>' + t(412, 258, 'IO0', 16, 'middle', 700, '#fff')
                 + f'<rect x="372" y="276" width="80" height="34" rx="6" fill="#2b2b2b" stroke="{HALO}" stroke-width="1.5"/>' + t(412, 298, 'GND', 16, 'middle', 700, '#fff')
                 + f'<path d="M462 253 h12 v40 h-12" fill="none" stroke="{CABLE["jumper"]}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>'
                 + t(480, 278, '점퍼', 14, 'start', 700, '#e8a317') + '</g>')
    else:
        o.append('<g data-f="~cam">' + t(372, 262, 'IO0 비움, 점퍼 없음', 14) + '</g>')
    title = '프로그램 올릴 때' if upload else '달릴 때'
    return svg(540, 320, f'ESP32-CAM 연결: {title}', ''.join(o))


CAM_ANSWER = '카메라에 꽂는 선은 달릴 때 2개(5V, GND), 프로그램 올릴 때 4개 + IO0 점퍼 1개가 전부입니다. UNO와는 연결하지 않습니다.'


def cam_template():
    fig = lambda svg_text, caption, cls='board real hscroll': f'<div class="{cls}"><figure>{svg_text}<figcaption>{caption}</figcaption></figure></div>'
    return ('<template id="cam-wiring">'
            f'<p class="answer"><b>{CAM_ANSWER}</b></p>'
            + fig(cam_pins(), '<span class="swipe">그림은 옆으로 밀어 봅니다. </span>ESP32-CAM의 핀 두 줄(AI-Thinker 순서, 벤더 사진의 보드 인쇄와 같음). 핀 이름은 보드 인쇄를 따릅니다. '
                              '쓰는 핀만 진하게 그렸습니다: 케이블의 빨강은 5V, 검정은 GND, 초록은 U0R, 흰색은 U0T이고, IO0은 바로 옆 GND와 점퍼로 잇습니다. VCC 핀은 전원 입력이 아니라 출력입니다. 5V를 VCC에 꽂으면 보드가 망가질 수 있으니 아무것도 꽂지 않습니다. 일부 보드에서 U0T 옆 모서리의 \'GND\'는 GND가 아니라 GND/R(리셋 선)입니다. 검정 선은 5V 옆 GND, IO0 점퍼는 IO0 옆 GND만 씁니다.')
            + '<div class="pair">'
            + fig(connection('upload'), '프로그램 올릴 때: 노트북 USB → USB-TTL 케이블 → 4가닥 + IO0-GND 점퍼.', 'board real')
            + fig(connection('run'), '달릴 때: 보조배터리 → 케이블 → 5V와 GND만. 초록·흰은 비우고 끝을 테이프로 감습니다. 점퍼는 뺍니다.', 'board real')
            + '</div></template>')


# What rc_cam prints on its serial port at 115200 (rc_cam.ino, camera_server.cpp) and the steps of an upload (rc_cam/README.md).
CAM_UPLOAD = [
    ('케이블을 노트북에 꽂고 ESP32-CAM에 빨강 → 5V, 검정 → GND, 초록 → U0R, 흰 → U0T를 꽂습니다. IO0과 바로 옆 GND를 점퍼로 잇습니다(U0T 옆 모서리 핀은 쓰지 않습니다).',
     '노트북에 직렬 포트가 생깁니다(Mac <code>/dev/cu.usbserial…</code>, Windows COM).'),
    ('Arduino IDE에서 <code>rc_cam/rc_cam.ino</code>를 엽니다(같은 폴더의 다른 파일도 스케치의 일부). 보드는 <b>AI Thinker ESP32-CAM</b>(Espressif의 esp32 코어, 3.3.12에서 시험), '
     'Partition Scheme는 기본값 <b>Huge APP (3MB No OTA/1MB SPIFFS)</b>, 포트는 위 직렬 포트를 고릅니다.',
     '도구 메뉴의 보드 이름이 AI Thinker ESP32-CAM입니다.'),
    ('보드의 RST 버튼을 누른 뒤 올리기를 누릅니다.',
     '아래 출력 창에 <code>Connecting....</code> 줄이 나온 뒤 올라가는 퍼센트가 진행됩니다.'),
    ('올리기가 끝나면 IO0 점퍼를 빼고 RST를 누릅니다.', '출력 창에 업로드가 끝났다는 메시지가 나옵니다. 점퍼를 빼지 않으면 보드가 업로드 모드로만 켜집니다.'),
    ('시리얼 모니터를 115200으로 엽니다.',
     '<code>[wifi] AP up: ssid=RC-CAM channel=6 ip=192.168.4.1</code>, <code>[cam] camera ready: sensor=…</code>(센서 이름), <code>[cam] HTTP server on port 80 ready</code>가 보입니다.'),
    ('노트북이나 휴대폰의 Wi-Fi 목록에서 RC-CAM에 접속합니다(비밀번호 <code>rccar1234</code>).',
     '시리얼 모니터에 <code>[wifi] client connected …</code> 줄이 나옵니다.'),
    ('브라우저에서 <code>http://192.168.4.1/</code>을 엽니다.',
     '영상이 나오고, 시리얼 모니터에 <code>[cam] stream started for …</code>가 나옵니다. 영상은 한 번에 한 화면에서만 나옵니다.'),
]


def cam_upload_template():
    return ('<template id="cam-upload"><ol class="steps">'
            + ''.join(f'<li>{s}<br><span class="ck2">보이는 것: {see}</span></li>' for s, see in CAM_UPLOAD) + '</ol></template>')


# ---- BX100: the 2S balance plug on the first pins of its pin row ------------------------------------------------------
BX_ANSWER = 'BX100에 꽂는 선은 리포의 밸런스 플러그 3가닥이 전부입니다. UNO와는 연결하지 않습니다.'


def bx100_wiring():
    o = ['<rect x="150" y="4" width="350" height="114" rx="8" fill="#1b1b1b"/>',
         '<rect x="210" y="24" width="150" height="50" rx="3" fill="#2a1414"/>' + t(285, 62, '7.8', 30, 'middle', 700, '#ff4d4d'),
         t(440, 42, 'BX100', 16, 'middle', 700, '#ffffff'), t(440, 64, '(부저 내장)', 12, 'middle', 400, '#cfd3d8')]
    names = ['−'] + [str(i) for i in range(1, 9)]
    for i, name in enumerate(names):
        x = 180 + i * 38
        used = i < 3
        o.append(f'<g data-f="{"bx100" if used else "~bx100"}">'
                 + f'<rect x="{x - 7}" y="118" width="14" height="30" fill="#c9a24a"/>' + t(x, 106, name, 17, 'middle', 700 if used else 400, '#ffffff') + '</g>')
    o.append('<g data-f="bx100">')
    o.append('<rect x="14" y="228" width="130" height="64" rx="6" fill="#f2f2f2" stroke="#8a94a3" stroke-width="2"/>'
             + t(79, 254, '2S 리포', 14, 'middle', 700, '#151a22') + t(79, 274, '밸런스 플러그', 13, 'middle', 400, '#151a22'))
    for k, (colour, name) in enumerate((('black', '검정'), ('grey', '가운데'), ('red', '빨강'))):
        x = 180 + k * 38
        yfrom = 238 + k * 16
        o.append(wire(f'M144 {yfrom} C 200 {yfrom}, {x - 30} 200, {x} 150', colour))
        o.append(t(300, 256 + k * 20, f'{name} 선 → {("−", "1", "2")[k]}번 핀', 14, 'start', 700))
    o.append('</g>')
    o.append('<g data-f="~bx100">' + t(300, 228, '3~8번 핀은 비움 (3셀 이상용)', 14, 'start') + '</g>')
    return svg(520, 300, 'BX100 핀 줄(− 1~8)과 2S 리포 밸런스 플러그 3가닥: 검정은 −, 가운데는 1, 빨강은 2', ''.join(o))


BX_READ = ('<ul class="read"><li>꽂으면 확인음과 함께 셀 전압이 차례로 나옵니다(2S는 셀 1, 셀 2).</li>'
           '<li>셀당 약 4.2V = 완충, 약 3.8V = 절반쯤. 경보는 셀당 3.5V이고, 셀 하나라도 그 아래면 큰 소리가 납니다(경보 전압은 제품에서 OFF, 2.7~3.8V로 바꿀 수 있습니다. 가운데 세팅 단추를 손톱으로 살짝 누릅니다).</li>'
           '<li>표시 정밀도는 ±0.01V. 다 쓰면 뽑습니다. 꽂혀 있으면 배터리를 계속 씁니다.</li></ul>')


def bx100_template():
    return ('<template id="bx100-wiring">'
            f'<p class="answer"><b>{BX_ANSWER}</b></p>'
            '<div class="board real hscroll"><figure>' + bx100_wiring()
            + '<figcaption><span class="swipe">그림은 옆으로 밀어 봅니다. </span>BX100의 핀 줄은 − 와 1~8입니다. 2S 리포의 밸런스 플러그는 선이 3가닥이라 앞의 세 핀(−, 1, 2)에만 꽂습니다: 검정이 −, 가운데 선이 1, 빨강이 2.</figcaption></figure></div>'
            + BX_READ + '</template>')
