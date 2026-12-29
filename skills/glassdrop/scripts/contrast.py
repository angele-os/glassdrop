#!/usr/bin/env python3
"""Contrast ratio between two colours (WCAG 2.2), and the nearest colour that passes. Needs only Python 3.9+.

usage: python3 contrast.py '#142446' '#d9dfe4' ['#other-text' '#other-background' ...]
Colours: #rgb, #rrggbb or #rrggbbaa (a transparent text colour is mixed with its background).
"""
import re
import sys

import safe  # noqa: F401  (its output is in UTF-8, on Windows too)


def parse(text):
    value = text.strip().lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8}", value):
        raise SystemExit(f"not a hexadecimal colour: {text}")
    if len(value) in (3, 4):
        value = "".join(c * 2 for c in value)
    channels = [int(value[k:k + 2], 16) for k in range(0, len(value), 2)]
    return channels[:3], (channels[3] / 255 if len(channels) == 4 else 1.0)


def luminance(rgb):
    linear = [c / 255 / 12.92 if c / 255 <= 0.04045 else ((c / 255 + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def ratio(a, b):
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def nearest(text, background, goal):
    """move the text towards black or white until it passes; None if it is impossible"""
    best = None
    for end in ((0, 0, 0), (255, 255, 255)):
        for step in range(1, 101):
            mixed = [round(c + (e - c) * step / 100) for c, e in zip(text, end)]
            if ratio(mixed, background) >= goal:
                if best is None or step < best[0]:
                    best = (step, mixed)
                break
    return "#" + "".join(f"{c:02x}" for c in best[1]) if best else None


def main():
    colours = sys.argv[1:]
    if not colours or len(colours) % 2 or colours[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if colours and colours[0] in ("-h", "--help") else 2
    failed = False
    for text, background in zip(colours[::2], colours[1::2]):
        (front, alpha), (back, _) = parse(text), parse(background)
        front = [f * alpha + b * (1 - alpha) for f, b in zip(front, back)]
        value = ratio(front, back)
        verdict = "text AAA" if value >= 7 else "text AA" if value >= 4.5 else "large text, icons and controls only" if value >= 3 else "not enough for anything that must be read"
        line = f"{text} on {background}: {value:.2f}:1, {verdict}"
        if value < 4.5:
            failed = True
            fix = nearest([round(c) for c in front], back, 4.5)
            line += f"; nearest text colour that passes: {fix}" if fix else ""
        print(line)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
