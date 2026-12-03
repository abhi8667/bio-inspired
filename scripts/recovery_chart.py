"""Render recovery and integrity rates from evaluation JSON Lines."""

import argparse
from collections import defaultdict
import json
from pathlib import Path
from statistics import mean

from PIL import Image, ImageDraw, ImageFont


def chart(source, output):
    groups = defaultdict(list)
    for line in source.read_text().splitlines():
        record = json.loads(line)
        scenario = record["scenario"]
        if scenario.startswith("random-"):
            groups[float(scenario.removeprefix("random-"))].append(record)
    if not groups:
        raise ValueError("Evaluation output has no random substitution runs")
    image = Image.new("RGB", (1100, 690), "#ffffff")
    draw = ImageDraw.Draw(image)
    title = ImageFont.load_default(32)
    body = ImageFont.load_default(20)
    small = ImageFont.load_default(16)
    draw.text((80, 45), "File recovery under seeded substitutions", font=title, fill="#12203b")
    draw.text((80, 94), "Kaggle Iris text, PNG and PDF fixtures", font=body, fill="#42536a")
    left, right, top, bottom = 125, 1020, 165, 560
    for pct in range(0, 101, 20):
        y = bottom - (bottom - top) * pct / 100
        draw.line((left, y, right, y), fill="#dce4ec", width=2)
        draw.text((left - 12, y), f"{pct}%", anchor="rm", font=small, fill="#42536a")
    palette = ("#1964b0", "#0d8068")
    spacing = (right - left) / len(groups)
    for i, (rate, rows) in enumerate(sorted(groups.items())):
        x = left + (i + 0.5) * spacing
        restored = [r["restored_affected_percent"] for r in rows if r["restored_affected_percent"] is not None]
        values = (mean(restored) if restored else 0, 100 * mean(r["byte_identical"] for r in rows))
        for offset, color, value in zip((-54, 9), palette, values):
            y = bottom - (bottom - top) * value / 100
            draw.rectangle((x + offset, y, x + offset + 45, bottom), fill=color)
            draw.text((x + offset + 22, y - 9), f"{value:.1f}%", anchor="ms", font=small, fill="#12203b")
        draw.text((x, bottom + 18), f"{rate * 100:g}%  ·  n={len(rows)}", anchor="mt", font=body, fill="#12203b")
    for x, color, label in ((150, palette[0], "Mean affected bytes restored"), (605, palette[1], "Byte-identical files")):
        draw.rectangle((x, 632, x + 18, 650), fill=color)
        draw.text((x + 28, 641), label, anchor="lm", font=body, fill="#12203b")
    image.save(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    chart(args.source, args.output)
