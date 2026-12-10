# Writes share/RC-racing-car-design.html: design/index.html with its photos embedded as data URIs, so the
# page opens as one file without the artifact (its code downloads need the artifact and do not work there).
import base64
import pathlib
import re

D = pathlib.Path(__file__).resolve().parent.parent
page = (D / 'index.html').read_text(encoding='utf-8')
cache = {}


def embed(m):
    path = m.group(2)
    if path not in cache:
        cache[path] = 'data:image/jpeg;base64,' + base64.b64encode((D / path).read_bytes()).decode()
    return f'{m.group(1)}="{cache[path]}"'


(D.parent / 'share' / 'RC-racing-car-design.html').write_text(re.sub(r'(src|href)="(photos/[^"]+\.jpg)"', embed, page), encoding='utf-8')
