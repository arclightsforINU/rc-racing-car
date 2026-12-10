"""Writes app/qml/images/shadow.png: a soft drop shadow for BorderImage (9-slice).

    python tools/make_shadow.py

A pre-rendered shadow looks the same on every GPU and in offscreen screenshots, where Qt's
MultiEffect does not render. Panels draw it with BorderImage borders of SLICE px.
"""
from pathlib import Path

import numpy as np
from PySide6.QtGui import QImage

BLUR = 22          # gaussian sigma * 2, px
RADIUS = 20        # corner radius of the panel the shadow sits under
SLICE = 64         # border width the BorderImage uses on each side
SIZE = SLICE * 2 + 2


def rounded_rect_mask(size: int, inset: int, radius: int) -> np.ndarray:
    y, x = np.mgrid[0:size, 0:size].astype(np.float32) + 0.5
    lo, hi = inset + radius, size - inset - radius
    dx = np.maximum(np.maximum(lo - x, x - hi), 0)
    dy = np.maximum(np.maximum(lo - y, y - hi), 0)
    return (np.hypot(dx, dy) <= radius).astype(np.float32)


def blur(image: np.ndarray, sigma: float) -> np.ndarray:
    half = int(sigma * 3)
    kernel = np.exp(-0.5 * (np.arange(-half, half + 1) / sigma) ** 2)
    kernel /= kernel.sum()
    rows = np.apply_along_axis(lambda r: np.convolve(r, kernel, mode="same"), 1, image)
    return np.apply_along_axis(lambda c: np.convolve(c, kernel, mode="same"), 0, rows)


def main() -> None:
    alpha = blur(rounded_rect_mask(SIZE, SLICE - RADIUS // 2, RADIUS), BLUR / 2)
    rgba = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    rgba[..., 3] = np.clip(alpha * 255, 0, 255).astype(np.uint8)
    image = QImage(rgba.data, SIZE, SIZE, SIZE * 4, QImage.Format.Format_RGBA8888)
    out = Path(__file__).resolve().parents[1] / "app" / "qml" / "images" / "shadow.png"
    image.save(str(out))
    print(out, SIZE)


if __name__ == "__main__":
    main()
