"""Screenshot-based text contrast check (jigkit design-check prototype).

Usage: python contrast_check.py <texts.json> <screenshot-with-text-hidden.png>

texts.json: [[label, x, y, w, h, color, font_size_px, font_weight], ...]
The screenshot must be taken with every glyph made transparent, so the pixels
inside each box are exactly what sits behind the text (glass blur, photo, tint).
"""
import json
import re
import sys

from PIL import Image


def parse_color(s):
    s = s.strip()
    if s.startswith("#"):
        h = s[1:]
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 1.0
    nums = [float(n) for n in re.findall(r"[\d.]+", s)]
    a = nums[3] if len(nums) > 3 else 1.0
    return nums[0], nums[1], nums[2], a


def lum(rgb):
    def ch(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def ratio(a, b):
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def check(items, img):
    rows = []
    px = img.convert("RGB").load()
    W, H = img.size
    for label, x, y, w, h, color, size, weight in items:
        r, g, b, a = parse_color(color)
        samples = []
        for yy in range(max(0, y), min(H, y + h)):
            for xx in range(max(0, x), min(W, x + w)):
                bg = px[xx, yy]
                fg = tuple(a * c + (1 - a) * k for c, k in zip((r, g, b), bg))
                samples.append(ratio(fg, bg))
        if not samples:
            continue
        samples.sort()
        worst = samples[len(samples) // 10]  # 10th percentile: the bright/dark spots behind the text
        large = size >= 24 or (size >= 18.66 and weight >= 700)
        need = 3.0 if large else 4.5
        rows.append((worst, need, label, size))
    return rows


def main():
    items = json.load(open(sys.argv[1], encoding="utf-8"))
    rows = check(items, Image.open(sys.argv[2]))
    fails = [r for r in rows if r[0] < r[1]]
    print(f"검사한 글자 {len(rows)}개, 기준 미달 {len(fails)}개")
    for worst, need, label, size in sorted(fails):
        print(f"  {worst:4.2f}:1 (기준 {need}) {size:>4}px  {label}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
