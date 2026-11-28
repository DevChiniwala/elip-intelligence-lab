"""Ensure explicitly colored text has sufficient contrast on warm UI surfaces."""
import re
from pathlib import Path

target = Path(__file__).resolve().parents[1] / "apps/web/src/app/globals.css"


def luminance(rgb):
    components = [v / 255 for v in rgb]
    linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in components]
    return sum(v * w for v, w in zip(linear, [.2126, .7152, .0722], strict=True))


surface = luminance([231, 232, 221])


def adjust(match):
    value = match[1]
    if len(value) != 7:
        return match[0]
    rgb = [int(value[i:i + 2], 16) for i in [1, 3, 5]]
    if luminance(rgb) > .9:
        return match[0]  # Light text on primary buttons retains its contrasting dark background.
    while (surface + .05) / (luminance(rgb) + .05) < 4.6:
        rgb = [max(0, v - 1) for v in rgb]
    return "color: #" + "".join(f"{v:02x}" for v in rgb)


target.write_text(re.sub(r"(?<![-\w])color:\s*(#[0-9a-fA-F]{6})", adjust, target.read_text(encoding="utf-8")), encoding="utf-8")
