# The demo build's keyboard map as an HTML fragment for the code section, from the program's own map
# (WheelMonitor/app/demo.py KEYS) and its Korean text (app/strings/demo.py), so the page cannot drift
# from what F1 shows in the program. Run with the program's requirements (it imports PySide6).
import html
import os
import sys

APP = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'software', 'WheelMonitor'))
sys.path[:0] = [APP, os.path.join(APP, 'app')]
from demo import KEYS  # noqa: E402
from strings.demo import KO  # noqa: E402


def keys(caption):
    return ' '.join(f'<kbd>{html.escape(part)}</kbd>' for part in caption.split())


groups = dict.fromkeys(key.group for key in KEYS)
cards = []
for group in groups:
    rows = ''.join(f'<tr><td>{keys(key.caption)}</td><td>{html.escape(KO["demo.key." + key.action])}</td></tr>'
                   for key in KEYS if key.group == group)
    cards.append(f'<div><b>{html.escape(KO["demo.group." + group])}</b><table class="keys"><tbody>{rows}</tbody></table></div>')
open(sys.argv[1], 'w', encoding='utf-8').write('<div class="dgrid">' + ''.join(cards) + '</div>\n')
