# One static page per stage 2 module (design/modules/<id>/index.html, with its photos beside it), made from the built
# design/index.html so the module pages and the main page share their sources: the part cards, the order list, the
# 1단계에서 바뀌는 것 items and the 2단계 점검 section: a module's card and drawings (pin map, mini breadboard,
# shield view) are that section's own elements with the module selected.
# Needs Google Chrome and uv; index.html must be built first (build.sh does).
# Run: uv run --python 3.12 --with playwright python module_pages.py [MODULE_ID ...]
import html
import re
import shutil
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

DESIGN = Path(__file__).resolve().parent.parent
PAGE = DESIGN / 'index.html'
OUT = DESIGN / 'modules'
MAIN_URL = 'https://claude.ai/artifact/Hm8XYMpYf65RgekkQyTgw2'

# id: the 2단계 점검 card id and the ORDER/MOVES/flow tag; parts: ids of the part cards (parts2.py CARDS);
# places: names in the 차에서 자리 table; sockets: UNO sockets solid in the shield view (None = no shield view);
# breadboard: whether the module has holes on the mini breadboard; pin_map: whether it has a pin on the pin map;
# slot_wires: whether the wire list is a step of its own (the camera's wires are already inside its order steps);
# procedure: id of a <template> with a longer procedure shown under the steps.
MODULES = [
    dict(id='bt', title='HC-06 블루투스', sub='무선 모듈: 노트북과 블루투스로 조종 신호를 주고받습니다.',
         parts=['hc06'], places=['HC-06'], sockets=['D0', 'D1'], breadboard=True, pin_map=True, slot_wires=True),
    dict(id='cam', title='ESP32-CAM 카메라', sub='앞 카메라: 자체 Wi-Fi로 영상을 보냅니다. USB-TTL 케이블과 보조배터리를 함께 씁니다.',
         parts=['cam', 'bank'], places=['ESP32-CAM', '보조배터리'], sockets=None, breadboard=False, pin_map=False, slot_wires=False,
         procedure='cam-upload'),
    dict(id='aa', title='AA 9V 전원', sub='UNO 전원: AA 건전지 6개 홀더와 5V·GND 둘째 줄.',
         parts=['aa'], places=['AA 홀더'], sockets=[], breadboard=True, pin_map=True, slot_wires=True),
    dict(id='sonar', title='앞 초음파 HC-SR04', sub='앞 장애물 거리를 잽니다.',
         parts=['sonar'], places=['앞 초음파', '앞 GND 레일 띠'], sockets=['D8', 'D12'], breadboard=True, pin_map=True, slot_wires=True),
    dict(id='tcrt', title='TCRT5000 바퀴 속도', sub='뒷바퀴의 흰 표시가 지나가는 것을 세어 바퀴 속도를 구합니다.',
         parts=['tcrt'], places=['TCRT5000'], sockets=['D2'], breadboard=True, pin_map=True, slot_wires=True),
    dict(id='bx100', title='BX100 리포 경보기', sub='리포 셀 전압을 보여 주고 낮으면 소리로 알립니다. UNO와 선으로 잇지 않습니다.',
         parts=['bx100'], places=['BX100'], sockets=None, breadboard=False, pin_map=False, slot_wires=False),
    dict(id='cap', title='470µF 서보 전원', sub='서보가 움직일 때 5.6V 전원이 흔들리지 않게 잡아 주는 콘덴서.',
         parts=['cap'], places=[], sockets=None, breadboard=True, pin_map=False, slot_wires=False),
]

CAPTURE_JS = """([id, parts, places, procedure]) => {
  const q = s => document.querySelector(s), all = (s, r = document) => [...r.querySelectorAll(s)];
  const sec = q('#stage2-check'), art = sec.querySelector(`.dcards>article[data-id="${id}"]`);
  const own = li => li.dataset.mod.split(' ').includes(id);
  const card = art.cloneNode(true);
  card.querySelector('p').remove();
  card.querySelectorAll('.phs').forEach(x => x.remove());
  return {
    job: art.querySelector('p').innerHTML,
    procedure: procedure ? q('#' + procedure).innerHTML : '',
    card: card.outerHTML,
    wires: art.querySelector('.dgrid ol').outerHTML,
    views: all('.board', sec).filter(b => !b.closest('.dcards')).map(b => b.previousElementSibling.outerHTML + b.outerHTML),
    order: all('#stage2-order ~ ol > li').filter(li => li.dataset.mod !== undefined).slice(0, 11)
      .map(li => ({mods: li.dataset.mod, slot: li.dataset.slot, html: li.innerHTML})),
    moves: all('#stage2-moves li').filter(own).map(li => li.innerHTML),
    flows: all('#stage2 .flow[data-mod]').filter(own).map(e => e.outerHTML),
    cards: parts.map(p => {
      const card = q('#pt2-' + p);
      return {title: card.querySelector('h3').firstChild.textContent.trim(), color: card.getAttribute('style'),
              figs: card.querySelector('.figs').outerHTML,
              dl: Object.fromEntries(all('dt', card).map(dt => [dt.textContent, dt.nextElementSibling.innerHTML])),
              id: p};
    }),
    places: places.map(n => all('#stage2-places ~ table tbody tr').find(tr => tr.cells[0].textContent === n).innerHTML),
    css: all('style').map(s => s.textContent).join('\\n'),
  };
}"""

ANCHOR_REF = re.compile(r'\((?:<a href="#[^"]*">[^<]*</a>(?:, )?)+\)')
UNDO = re.compile(r'<br><span class="ck2">되돌리기:.*?</span>')
ANCHOR = re.compile(r'<a href="#[^"]*">([^<]*)</a>')


def local(text):
    """A main-page list item for a page where the in-page anchors of the main page do not exist."""
    text = ANCHOR_REF.sub('', text)
    text = text.replace('안 되면 아래 <a href="#stage2-check">2단계 점검</a>.', '안 되면 아래 "확인 / 안 될 때"를 봅니다.')
    text = text.replace('href="#code"', f'href="{MAIN_URL}#code"')
    return ANCHOR.sub(r'\1', text)


def steps(m, d):
    items = []
    for o in d['order']:
        if o['slot'] == 'moves':
            if d['moves']:
                items.append('1단계에서 바꿉니다 (이것만 바꾸고 나머지 1단계 선은 그대로):<ol>' + ''.join(f'<li>{x}</li>' for x in d['moves']) + '</ol>')
        elif o['slot'] == 'wires':
            if m['slot_wires']:
                undo = UNDO.search(o['html'])
                items.append('선을 꽂습니다 (위 배선 카드의 연결과 같습니다):' + d['wires'] + (undo.group(0) if undo else ''))
        elif m['id'] in o['mods'].split():
            items.append(local(o['html']))
    out = '<ol class="steps">' + ''.join(f'<li>{x}</li>' for x in items) + '</ol>'
    return out + ('<h3>프로그램 올리는 순서와 화면에 보이는 것</h3>' + d['procedure'] if d['procedure'] else '')


def appearance(d):
    out = []
    for c in d['cards']:
        out.append(f'<article class="pt" style="{c["color"]}"><h3>{c["title"]}</h3>{c["figs"]}<dl><dt>생김새</dt><dd>{c["dl"]["생김새"]}</dd></dl></article>')
    return '<div class="pts">' + ''.join(out) + '</div>'


def wiring(m, d):
    """The 2단계 점검 view with this module selected: its card and the drawings, as the check section draws them
    (views: pin map, mini breadboard, shield)."""
    shown = [v for v, on in zip(d['views'], (m['pin_map'], m['breadboard'], m['sockets'] is not None)) if on]
    return '<div class="dcards">' + d['card'] + '</div>' + ''.join(shown) + ''.join(d['flows'])


def placement(m, d):
    out = ''.join(f'<h3>{c["title"]}</h3><p>{c["dl"]["차에서 자리"]}</p>' if len(d['cards']) > 1 else f'<p>{c["dl"]["차에서 자리"]}</p>' for c in d['cards'])
    if d['places']:
        out += ('<table><thead><tr><th>부품</th><th>자리</th><th>방향·고정</th></tr></thead><tbody>'
                + ''.join(f'<tr>{r}</tr>' for r in d['places']) + '</tbody></table>')
    return out


def checks(m, d):
    return ''.join(f'<p>{c["dl"]["확인"]}</p>' for c in d['cards']) + '<p>안 될 때 볼 곳은 위 배선의 카드에 있습니다.</p>'


def section(title, body, cls='', attrs=''):
    return f'<section class="band{cls}"{attrs}><div class="hd"><h2>{title}</h2></div>{body}</section>'


def page(m, d):
    full = f'RC카 2단계 · {m["title"]}'
    meta = (f'A single-module build page for a student RC racing car: photos, working principle, wiring on the breadboard, '
            f'steps, placement on the car and checks for one stage 2 part ({html.escape(m["title"])}). Korean text with wiring drawings.')
    body = ''.join([
        section('부품 생김새', appearance(d)),
        section('동작 원리', f'<p>{d["job"]}</p>'),
        section('배선', wiring(m, d), ' ck', f' data-sel="{m["id"]}"'),
        section('꽂는 방법', steps(m, d)),
        section('배치', placement(m, d)),
        section('확인 / 안 될 때', checks(m, d)),
    ])
    return f'''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{full}</title>
<meta name="claude:search" content="{meta}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700;900&display=swap" rel="stylesheet">
<style>
{d['css']}
</style>
</head>
<body>
<header class="top">
<h1>{m['title']}</h1>
<p>RC카 2단계 모듈 한 가지만 모은 페이지입니다. {m['sub']} 전체 설계: <a href="{MAIN_URL}">RC 레이싱카 설계</a></p>
</header>
<main id="stage2">
{body}
</main>
<section class="band"><p><a href="{MAIN_URL}">RC 레이싱카 설계</a>로 돌아가기</p></section>
</body>
</html>
'''


def main():
    wanted = set(sys.argv[1:])
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='chrome')
        pg = browser.new_page(viewport={'width': 1100, 'height': 900})
        problems = []
        pg.on('pageerror', lambda e: problems.append(f'page error: {e}'))
        pg.on('console', lambda m: m.type == 'error' and problems.append(f'console error: {m.text}'))
        pg.goto(PAGE.as_uri(), wait_until='load')
        for m in MODULES:
            if wanted and m['id'] not in wanted:
                continue
            pg.locator(f'#stage2-check .fx button[data-id="{m["id"]}"]').click()
            d = pg.evaluate(CAPTURE_JS, [m['id'], m['parts'], m['places'], m.get('procedure')])
            out = OUT / m['id']
            (out / 'photos').mkdir(parents=True, exist_ok=True)
            html_text = page(m, d)
            for name in sorted(set(re.findall(r'src="photos/([^"]+)"', html_text))):
                shutil.copy(DESIGN / 'photos' / name, out / 'photos' / name)
            (out / 'index.html').write_text(html_text, encoding='utf-8')
            print('wrote', out / 'index.html', len(html_text))
        browser.close()
    if problems:
        sys.exit('module_pages: ' + '; '.join(problems))


if __name__ == '__main__':
    main()
