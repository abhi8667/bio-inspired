"""Build three benchmark formats from the CC0 Kaggle Iris dataset."""

import argparse
import csv
from io import StringIO
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageDraw


def fixtures(archive, output):
    output.mkdir(parents=True, exist_ok=True)
    with ZipFile(archive) as source:
        data = source.read("Iris.csv")
    (output / "iris.txt").write_bytes(data)
    rows = list(csv.DictReader(StringIO(data.decode("utf-8"))))
    image = Image.new("RGB", (640, 420), "#f8fafc")
    draw = ImageDraw.Draw(image)
    draw.text((36, 18), "Iris dataset — petal length and width", fill="#172a48")
    draw.line([(45, 365), (605, 365)], fill="#172a48", width=2)
    draw.line([(45, 365), (45, 48)], fill="#172a48", width=2)
    colors = {"Iris-setosa": "#2661be", "Iris-versicolor": "#148664", "Iris-virginica": "#b94756"}
    for row in rows:
        x = 45 + float(row["PetalLengthCm"]) * 77
        y = 365 - float(row["PetalWidthCm"]) * 118
        draw.ellipse((x - 3, y - 3, x + 3, y + 3), fill=colors[row["Species"]])
    for i, (name, color) in enumerate(colors.items()):
        draw.text((50 + i * 170, 386), name, fill=color)
    image.save(output / "iris.png")
    image.save(output / "iris.pdf", title="Kaggle Iris observations")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    fixtures(args.archive, args.output)
