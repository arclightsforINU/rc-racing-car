# Exports the "1단계 점검" cards and drawings of design/index.html for the laptop program: one circuits.json
# (Korean and English texts as Qt RichText, plus image names) and the PNGs of the three drawings dimmed to each
# function's circuit. Needs Google Chrome; index.html must be built first (build.sh does).
# Run: uv run --python 3.12 --with playwright --with pillow python export_circuits.py [OUT_DIR]
import hashlib
import io
import json
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

DESIGN = Path(__file__).resolve().parent.parent
PAGE = DESIGN / "index.html"
DEFAULT_OUT = DESIGN.parent / "software" / "WheelMonitor" / "carlink" / "circuit_data"
SOURCES = ["src/check.js", "src/base.html", "scripts/real.py", "scripts/rail.py"]
DEFAULT_TITLES = {"ko": ("연결", "안 될 때 볼 곳"), "en": ("Connection", "If it does not work")}
SCALE = 1.5
PALETTE_COLORS = 128

# Qt RichText knows only a small HTML subset and no CSS variables, so the card HTML is reduced to it in the
# page, where getComputedStyle resolves the colours. Any other tag stops the export so it gets noticed.
CONVERT_JS = """
(htmls) => {
  const hex = (css) => {
    const m = css.match(/^rgb\\((\\d+), (\\d+), (\\d+)\\)$/);
    if (!m) throw new Error('unresolved colour: ' + css);
    return m.slice(1).map(v => (+v).toString(16).padStart(2, '0')).join('');
  };
  const lin = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
  const textOn = h => {
    const [r, g, b] = [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16));
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b) > 0.179 ? '000000' : 'ffffff';
  };
  const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  const walk = (node) => [...node.childNodes].map(c => {
    if (c.nodeType === Node.TEXT_NODE) return esc(c.textContent);
    if (c.nodeType !== Node.ELEMENT_NODE) throw new Error('unsupported node type ' + c.nodeType);
    const tag = c.localName, cls = c.className;
    if (tag === 'b') return '<b>' + walk(c) + '</b>';
    if (tag === 'br') return '<br>';
    if (tag === 'a') return walk(c);
    if (tag === 'span' && cls === 'wn') {
      const bg = hex(getComputedStyle(c).borderTopColor);
      return `<span style="background-color:#${bg};color:#${textOn(bg)}">&nbsp;${walk(c)}&nbsp;</span>`;
    }
    if (tag === 'i' && cls === 'sw') {
      return `<span style="background-color:#${hex(getComputedStyle(c).backgroundColor)}">&nbsp;&nbsp;&nbsp;</span>`;
    }
    throw new Error('unsupported tag <' + tag + (cls ? ' class="' + cls + '"' : '') + '> in: ' + c.parentNode.innerHTML);
  }).join('');
  const box = document.createElement('div');
  document.body.append(box);
  try {
    return htmls.map(h => { box.innerHTML = h; return walk(box); });
  } finally { box.remove(); }
}
"""

RESOLVE_COLORS_JS = """
(colors) => {
  const p = document.createElement('span');
  document.body.append(p);
  try {
    return colors.map(c => {
      p.style.color = '';
      p.style.color = c;
      const m = getComputedStyle(p).color.match(/^rgb\\((\\d+), (\\d+), (\\d+)\\)$/);
      if (!m) throw new Error('unresolved colour: ' + c);
      return '#' + m.slice(1).map(v => (+v).toString(16).padStart(2, '0')).join('');
    });
  } finally { p.remove(); }
}
"""

# Transitions off so the dimming has settled when the screenshot is taken; the sticky bars would otherwise cover
# the drawing that Playwright scrolls to the top of the viewport.
PREP_CSS = "*,*::before,*::after{transition:none!important;animation:none!important} nav,.fx{position:static!important}"

SETTLE_JS = "new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))"


def fail(message):
    sys.exit(f"export_circuits: {message}")


def sha256(rel):
    # Line endings are normalised so a Windows checkout with CRLF gives the same digest.
    return hashlib.sha256((DESIGN / rel).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def texts(entry, lang):
    block = entry if lang == "ko" else entry.get("en")
    if block is None:
        fail(f"{entry['id']}: missing en block")
    ph, ch = DEFAULT_TITLES[lang]
    return {
        "title": block.get("t"),
        "pin": block.get("pin", entry.get("pin")),
        "job": block.get("job"),
        "pathTitle": block.get("ph", ph),
        "checkTitle": block.get("ch", ch),
        "path": block.get("path"),
        "check": block.get("chk"),
    }


def validate(entry_id, lang, t):
    for field, value in t.items():
        items = value if isinstance(value, list) else [value]
        if not items or any(not isinstance(i, str) or not i.strip() for i in items):
            fail(f"{entry_id}: {lang}.{field} is missing, empty or not text")


def convert_texts(page, t):
    flat = [t[k] for k in ("title", "pin", "job", "pathTitle", "checkTitle")] + t["path"] + t["check"]
    out = iter(page.evaluate(CONVERT_JS, flat))
    scalars = {k: next(out) for k in ("title", "pin", "job", "pathTitle", "checkTitle")}
    return {**scalars, "path": [next(out) for _ in t["path"]], "check": [next(out) for _ in t["check"]]}


def shrink(png):
    img = Image.open(io.BytesIO(png)).convert("RGB")
    out = io.BytesIO()
    img.quantize(colors=PALETTE_COLORS, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(out, "PNG", optimize=True)
    return out.getvalue()


def main():
    out_dir = (Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT).resolve()
    if not PAGE.is_file():
        fail(f"{PAGE} is missing; run design/scripts/build.sh first")

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        context = browser.new_context(viewport={"width": 1400, "height": 1000}, device_scale_factor=SCALE)
        page = context.new_page()
        problems = []
        page.on("pageerror", lambda e: problems.append(f"page error: {e}"))
        page.on("console", lambda m: m.type == "error" and problems.append(f"console error: {m.text}"))
        page.goto(PAGE.as_uri(), wait_until="load")
        page.add_style_tag(content=PREP_CSS)
        if problems:
            fail("; ".join(problems))
        page.emulate_media(color_scheme="light")

        dbg = page.evaluate("window.circuitCheck.dbg")
        colors = page.evaluate(RESOLVE_COLORS_JS, [d["c"] for d in dbg])
        circuits = {}
        for d, color in zip(dbg, colors):
            ko, en = texts(d, "ko"), texts(d, "en")
            validate(d["id"], "ko", ko)
            validate(d["id"], "en", en)
            for field in ("path", "check"):
                if len(ko[field]) != len(en[field]):
                    fail(f"{d['id']}: {field} has {len(ko[field])} Korean but {len(en[field])} English items")
            circuits[d["id"]] = {
                "color": color,
                "ko": convert_texts(page, ko),
                "en": convert_texts(page, en),
                "images": {
                    "pins": {s: f"{d['id']}-pins-{s}.png" for s in ("light", "dark")},
                    "shield": f"{d['id']}-shield.png",
                    "rails": {s: f"{d['id']}-rails-{s}.png" for s in ("light", "dark")},
                },
            }

        figures = page.locator("#stage1-check .board svg")
        if figures.count() != 3:
            fail(f"expected 3 drawings in #stage1-check, found {figures.count()}")
        pins, shield, rails = figures.nth(0), figures.nth(1), figures.nth(2)
        if pins.get_attribute("id") != "w1c":
            fail("the first drawing of #stage1-check is not the pin map #w1c")

        out_dir.mkdir(parents=True, exist_ok=True)
        written = {"circuits.json"}

        def shoot(element, name):
            (out_dir / name).write_bytes(shrink(element.screenshot()))
            written.add(name)

        for scheme in ("light", "dark"):
            page.emulate_media(color_scheme=scheme)
            for entry_id, c in circuits.items():
                page.evaluate("id => window.circuitCheck.pick(id)", entry_id)
                page.evaluate(SETTLE_JS)
                shoot(pins, c["images"]["pins"][scheme])
                shoot(rails, c["images"]["rails"][scheme])
                if scheme == "light":
                    shoot(shield, c["images"]["shield"])
        browser.close()

    document = {"sources": {rel: sha256(rel) for rel in SOURCES}, "circuits": circuits}
    (out_dir / "circuits.json").write_bytes((json.dumps(document, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))

    for stale in out_dir.glob("*.png"):
        if stale.name not in written:
            stale.unlink()
    total = sum((out_dir / n).stat().st_size for n in written if n.endswith(".png"))
    print(f"wrote {len(written) - 1} PNGs ({total / 1e6:.2f} MB) and circuits.json to {out_dir}")


main()
