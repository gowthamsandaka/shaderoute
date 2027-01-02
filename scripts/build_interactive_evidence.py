#!/usr/bin/env python3
"""Compose real panel captures beside the supplied illustrative concepts."""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / "docs/screenshots/interactive"
NAVY = "#071525"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--concepts", nargs=4, type=Path, required=True,
                    metavar=("STORYBOARD", "METHOD", "STREET", "THREE_SCREEN"))
parser.add_argument("--capture-directory", type=Path, default=DIRECTORY,
                    help="Browser-verified panel captures to compose, such as the noon run.")
args = parser.parse_args()
panels = json.loads((ROOT / "grafana/dashboards/shaderoute-interactive.json").read_text(encoding="utf-8"))["panels"]
concepts = [Image.open(path).convert("RGB") for path in args.concepts]


def stitch(ids, width):
    images = {i: Image.open(args.capture_directory / f"{width}-panel-{i}.png").convert("RGB") for i in ids}
    full = Image.open(args.capture_directory / f"{width}-panel-1.png")
    gap = 10
    if width < 600:
        canvas = Image.new("RGB", (full.width, sum(image.height + gap for image in images.values()) - gap), NAVY)
        y = 0
        for image in images.values():
            canvas.paste(image, (0, y))
            y += image.height + gap
    else:
        row = (full.height + gap) / panels[0]["gridPos"]["h"]
        column = (full.width + gap) / 24
        origin = min(panels[i - 1]["gridPos"]["y"] for i in ids)
        height = max(round((panels[i - 1]["gridPos"]["y"] - origin) * row) + images[i].height for i in ids)
        canvas = Image.new("RGB", (full.width, height), NAVY)
        for i, image in images.items():
            position = panels[i - 1]["gridPos"]
            canvas.paste(image, (round(position["x"] * column), round((position["y"] - origin) * row)))
    return canvas


def resize(image, width):
    return image.resize((width, round(image.height * width / image.width)), Image.Resampling.LANCZOS)


for width in (1920, 1366, 390):
    stitch(range(1, 30), width).save(DIRECTORY / f"{width}-full-grid.png")

chapters = [(1, [1, 2, 3, 4]), (2, [5, 6, 7]), (3, [8, 9, 10, 11, 12, 13]),
            (4, [14, 15, 16, 17]), (5, list(range(22, 30)))]
for chapter, ids in chapters:
    reference = concepts[3] if chapter < 4 else concepts[2 if chapter == 4 else 1]
    if chapter < 4:
        part = reference.width / 3
        reference = reference.crop((round((chapter - 1) * part), 0, round(chapter * part), reference.height))
    columns = [resize(reference, 420), resize(stitch(ids, 1920), 880), stitch(ids, 390)]
    image = Image.new("RGB", (sum(column.width for column in columns) + 80,
                              max(column.height for column in columns) + 60), NAVY)
    draw = ImageDraw.Draw(image)
    x = 20
    for label, column in zip(("Concept · illustrative", "Actual 1920px · panel captures", "Actual 390px"), columns):
        draw.text((x, 18), label, fill="#f4eee2")
        image.paste(column, (x, 48))
        x += column.width + 20
    image.save(DIRECTORY / f"chapter-{chapter}-comparison.png")
    stitch(ids, 1920).save(DIRECTORY / f"chapter-{chapter}-desktop.png")
    stitch(ids, 390).save(DIRECTORY / f"chapter-{chapter}-phone.png")

overview = resize(concepts[0], 900)
image = Image.new("RGB", (900, overview.height + 48), NAVY)
ImageDraw.Draw(image).text((20, 18), "Supplied storyboard · illustrative design reference", fill="#f4eee2")
image.paste(overview, (0, 48))
image.save(DIRECTORY / "storyboard-reference.png")
print("Built five concept comparisons and three full grids from unaltered real panel captures")
