#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (C) 2026 Avnet
"""Builds the blood-cell picture set of the visual inspection example from the NIH malaria cell images.

The source is the malaria single-cell image set of the U.S. National Library of Medicine
(NLM-Falciparum-Thin-Cell-Images): 27,558 microscope photos of single red blood cells from thin blood smears,
half of them labelled parasitized, half uninfected.

    https://lhncbc.nlm.nih.gov/LHC-research/LHC-projects/image-processing/malaria-datasheet.html

Courtesy of the National Library of Medicine: the credit its web policy asks for. The data sheet states no
licence for the pictures, and the MIT licence of this file covers the tool, not the pictures.

This tool takes a few hundred of them and writes three folders:

    training/   uninfected cells, named for Edge Impulse:   "no anomaly.cell-0001.jpg"
    testing/    uninfected and parasitized cells:           "no anomaly.cell-t001.jpg", "anomaly.cell-t001.jpg"
    samples/    pictures for the app's page:                "uninfected-01.jpg", "parasitized-01.jpg",
                                                            "parasitized-faint-01.jpg"

Edge Impulse reads the label from the file name, up to the first dot.

Only clear-cut pictures are used, unless --no-filter is given. The labels of the source set are not perfect: some
cells labelled uninfected show a stain, and some labelled parasitized show nothing a camera can see. A visual
anomaly model is trained on the normal class alone, so a few wrong pictures there are enough to hide the real ones.
The tool therefore measures how much of each cell is clearly darker than the rest of it, and keeps:

    as normal    cells with no dark spot at all, of a regular round shape
    as anomaly   cells with a dark spot that is easy to see
    as "faint"   parasitized cells with a small spot, for the samples only: expect the lowest scores from them

Results with this selection are better than they would be on the whole set. That is the point of a workshop
example, and the reason it is not a diagnostic test.

Needs Python 3.9 or later and Pillow (pip install pillow).

    python make_cell_images.py                      # downloads cell_images.zip (337 MB) into the current folder
    python make_cell_images.py --source cell_images.zip --out cells-dataset
    python make_cell_images.py --source path/to/extracted/cell_images
    python make_cell_images.py --background black   # keep the black the source pictures are cut out on
"""

import argparse
import csv
import io
import random
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

from PIL import Image, ImageChops, ImageFilter, ImageStat

SOURCE_URL = "https://data.lhncbc.nlm.nih.gov/public/Malaria/cell_images.zip"
SOURCE_PAGE = "https://lhncbc.nlm.nih.gov/LHC-research/LHC-projects/image-processing/malaria-datasheet.html"
ZIP_NAME = "cell_images.zip"
CLASSES = ("Uninfected", "Parasitized")

BACKGROUND_MAX = 24  # the source pictures are cut out on black: anything brighter belongs to the cell
EDGE_PX = 7  # the cut-out edge is jagged and shaded: it is left out of the measurement
RIM_PX = 5  # --background cell paints over this much of the cut-out's dark rim together with the background
SPOT_DARKER = 0.16  # a pixel this much darker than the cell's median brightness counts as a spot
STRONG_DARKER = 0.30  # ... and this much darker as a strong spot
MIN_SIDE_PX = 100
MAX_ASPECT = 1.25
MIN_FILL = 0.62  # share of the picture the cell covers: fragments and odd shapes fall below

NORMAL_MAX_SPOT = 0.0  # normal pictures: no spot at all
ANOMALY_MIN_STRONG = 0.012  # anomaly pictures: at least this share of the cell is a strong spot
FAINT_SPOT = (0.006, 0.014)  # "faint" samples: a small spot ...
FAINT_MAX_STRONG = 0.004  # ... that is not strong


def measure(image):
    """How much of the cell is clearly darker than the rest of it, and how regular its outline is.

    Returns a dict, or None when the picture holds too little cell to measure.
    """
    image = image.convert("RGB")
    red, green, blue = image.split()
    brightest = ImageChops.lighter(ImageChops.lighter(red, green), blue)
    cell = brightest.point(lambda v: 255 if v > BACKGROUND_MAX else 0)
    inner = cell.filter(ImageFilter.MinFilter(EDGE_PX))
    inner_px = inner.histogram()[255]
    if inner_px < 500:
        return None

    luma = image.convert("L")
    median = ImageStat.Stat(luma, inner).median[0]

    def share_darker(by):
        cut = median * (1.0 - by)
        dark = luma.point(lambda v: 255 if v < cut else 0)
        return ImageChops.darker(dark, inner).histogram()[255] / inner_px

    width, height = image.size
    return {
        "width": width,
        "height": height,
        "fill": cell.histogram()[255] / float(width * height),
        "spot": share_darker(SPOT_DARKER),
        "strong": share_darker(STRONG_DARKER),
    }


def regular(m):
    return (
        min(m["width"], m["height"]) >= MIN_SIDE_PX
        and max(m["width"], m["height"]) / min(m["width"], m["height"]) <= MAX_ASPECT
        and m["fill"] >= MIN_FILL
    )


def kind_of(label, m, filtered):
    """The use a picture is fit for: 'normal', 'anomaly', 'faint' or None."""
    if not filtered:
        return "normal" if label == "Uninfected" else "anomaly"
    if m is None or not regular(m):
        return None
    if label == "Uninfected":
        return "normal" if m["spot"] <= NORMAL_MAX_SPOT else None
    if m["strong"] >= ANOMALY_MIN_STRONG:
        return "anomaly"
    if FAINT_SPOT[0] <= m["spot"] <= FAINT_SPOT[1] and m["strong"] <= FAINT_MAX_STRONG:
        return "faint"
    return None


def squared(image, size, background="cell"):
    """The cell centred on a square, so that no resize mode of the training tool crops or stretches it.

    background "cell" paints the black the source pictures are cut out on, and the dark rim of the cut-out, in
    the cell's own median colour: the outline of the cell then stands out less than a stain inside it, which is
    what the model is meant to find. "black" keeps the black.
    """
    image = image.convert("RGB")
    fill = (0, 0, 0)
    if background == "cell":
        red, green, blue = image.split()
        brightest = ImageChops.lighter(ImageChops.lighter(red, green), blue)
        cell = brightest.point(lambda v: 255 if v > BACKGROUND_MAX else 0)
        inner = cell.filter(ImageFilter.MinFilter(RIM_PX))
        if inner.histogram()[255] >= 500:
            fill = tuple(int(v) for v in ImageStat.Stat(image, inner).median)
            painted = Image.new("RGB", image.size, fill)
            painted.paste(image, mask=inner)
            image = painted
    side = max(image.size)
    square = Image.new("RGB", (side, side), fill)
    square.paste(image, ((side - image.width) // 2, (side - image.height) // 2))
    return square.resize((size, size), Image.LANCZOS)


# ---- Where the source pictures come from: the zip as downloaded, or a folder it was extracted to ----

class ZipSource:
    def __init__(self, path):
        self.archive = zipfile.ZipFile(path)

    def names(self, label):
        out = []
        for name in self.archive.namelist():
            parts = PurePosixPath(name).parts
            # ".../cell_images/Parasitized/x.png"; some copies of the set repeat the tree one level down
            if len(parts) >= 2 and parts[-2] == label and name.lower().endswith(".png") and parts.count("cell_images") <= 1:
                out.append(name)
        return sorted(out, key=lambda n: PurePosixPath(n).name)

    def open(self, name):
        return Image.open(io.BytesIO(self.archive.read(name)))


class FolderSource:
    def __init__(self, path):
        self.root = path

    def names(self, label):
        folders = [f for f in (self.root / label, self.root / "cell_images" / label) if f.is_dir()]
        if not folders:
            return []
        return sorted((str(p) for p in folders[0].iterdir() if p.suffix.lower() == ".png"), key=lambda n: Path(n).name)

    def open(self, name):
        return Image.open(name)


def download(url, target):
    print(f"Downloading {url}")
    print(f"  to {target} (about 337 MB)")
    partial = target.with_name(target.name + ".part")
    with urllib.request.urlopen(url, timeout=60) as response, open(partial, "wb") as out:
        total = int(response.headers.get("Content-Length") or 0)
        done = 0
        last_shown = -1
        while True:
            block = response.read(1 << 20)
            if not block:
                break
            out.write(block)
            done += len(block)
            shown = done * 20 // total if total else done >> 25
            if shown != last_shown:
                last_shown = shown
                print(f"  {done >> 20} MB" + (f" of {total >> 20} MB" if total else ""), flush=True)
    if total and done != total:
        partial.unlink()
        raise SystemExit(f"The download stopped at {done} of {total} bytes. Run the tool again.")
    partial.replace(target)


def open_source(argument):
    if argument:
        path = Path(argument)
        if path.is_dir():
            return FolderSource(path), str(path)
        if path.is_file():
            return ZipSource(path), str(path)
        raise SystemExit(f"--source: no such file or folder: {path}")
    path = Path.cwd() / ZIP_NAME
    if not path.is_file():
        download(SOURCE_URL, path)
    return ZipSource(path), str(path)


# ---- Selection ----

def select(source, label, wanted, filtered, rng):
    """Goes through the pictures of one label in random order until every kind has as many as wanted.

    `wanted` maps a kind to a count. Returns {kind: [(source_name, measurement), ...]}.
    """
    names = source.names(label)
    if not names:
        raise SystemExit(f"No '{label}' pictures found in the source. It should hold cell_images/{label}/*.png")
    rng.shuffle(names)
    found = {kind: [] for kind in wanted}
    for name in names:
        if all(len(found[kind]) >= count for kind, count in wanted.items()):
            break
        try:
            m = measure(source.open(name))
        except Exception as e:  # an unreadable file in the source is skipped, not fatal
            print(f"  skipped {Path(name).name}: {e}")
            continue
        kind = kind_of(label, m, filtered)
        if kind in found and len(found[kind]) < wanted[kind]:
            found[kind].append((name, m))
    for kind, count in wanted.items():
        if len(found[kind]) < count:
            raise SystemExit(f"Only {len(found[kind])} of {count} '{kind}' pictures found among {len(names)} labelled {label}.")
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("--source", help=f"{ZIP_NAME} or the folder it was extracted to; without it the zip is looked for in the current folder and downloaded if missing")
    parser.add_argument("--out", default="cells-dataset", help="output folder; its training, testing and samples folders are replaced")
    parser.add_argument("--train", type=int, default=300, help="uninfected cells for training")
    parser.add_argument("--test-normal", type=int, default=60, help="uninfected cells for testing")
    parser.add_argument("--test-anomaly", type=int, default=60, help="parasitized cells for testing")
    parser.add_argument("--sample-normal", type=int, default=6, help="uninfected cells for the app's page")
    parser.add_argument("--sample-anomaly", type=int, default=8, help="parasitized cells for the app's page")
    parser.add_argument("--sample-faint", type=int, default=2, help="parasitized cells with a faint spot for the app's page")
    parser.add_argument("--size", type=int, default=256, help="side of the square output pictures, in pixels")
    parser.add_argument("--quality", type=int, default=92, help="JPEG quality")
    parser.add_argument("--seed", type=int, default=2026, help="the same seed and source give the same set")
    parser.add_argument("--no-filter", action="store_true", help="take the pictures at random by their label, without keeping only the clear-cut ones")
    parser.add_argument("--background", choices=("cell", "black"), default="cell", help="what surrounds the cell: the cell's own median colour (default), or the black of the source pictures")
    args = parser.parse_args()

    filtered = not args.no_filter
    if not filtered and args.sample_faint:
        print("--no-filter: no 'faint' samples are picked")
        args.sample_faint = 0

    source, source_name = open_source(args.source)
    rng = random.Random(args.seed)

    print("Choosing uninfected cells...")
    normal = select(source, "Uninfected", {"normal": args.train + args.test_normal + args.sample_normal}, filtered, rng)["normal"]
    print("Choosing parasitized cells...")
    wanted = {"anomaly": args.test_anomaly + args.sample_anomaly}
    if args.sample_faint:
        wanted["faint"] = args.sample_faint
    infected = select(source, "Parasitized", wanted, filtered, rng)

    train = normal[: args.train]
    test_normal = normal[args.train : args.train + args.test_normal]
    sample_normal = normal[args.train + args.test_normal :]
    test_anomaly = infected["anomaly"][: args.test_anomaly]
    sample_anomaly = infected["anomaly"][args.test_anomaly :]
    sample_faint = infected.get("faint", [])

    plan = (
        [("training", f"no anomaly.cell-{i:04d}.jpg", item) for i, item in enumerate(train, 1)]
        + [("testing", f"no anomaly.cell-t{i:03d}.jpg", item) for i, item in enumerate(test_normal, 1)]
        + [("testing", f"anomaly.cell-t{i:03d}.jpg", item) for i, item in enumerate(test_anomaly, 1)]
        + [("samples", f"uninfected-{i:02d}.jpg", item) for i, item in enumerate(sample_normal, 1)]
        + [("samples", f"parasitized-{i:02d}.jpg", item) for i, item in enumerate(sample_anomaly, 1)]
        + [("samples", f"parasitized-faint-{i:02d}.jpg", item) for i, item in enumerate(sample_faint, 1)]
    )

    out = Path(args.out)
    for folder in ("training", "testing", "samples"):
        if (out / folder).exists():
            shutil.rmtree(out / folder)
        (out / folder).mkdir(parents=True)

    with open(out / "manifest.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["folder", "file", "source_file", "source_label", "dark_spot_share", "strong_spot_share"])
        for folder, file_name, (name, m) in plan:
            squared(source.open(name), args.size, args.background).save(out / folder / file_name, quality=args.quality)
            label = "Uninfected" if "uninfected" in file_name or file_name.startswith("no anomaly") else "Parasitized"
            writer.writerow([folder, file_name, Path(name).name, label, f"{m['spot']:.4f}" if m else "", f"{m['strong']:.4f}" if m else ""])

    (out / "SOURCE.txt").write_text(
        "Pictures in training/, testing/ and samples/ come from the malaria single-cell image set\n"
        "(NLM-Falciparum-Thin-Cell-Images) of the Lister Hill National Center for Biomedical Communications,\n"
        "U.S. National Library of Medicine:\n"
        f"{SOURCE_PAGE}\n"
        "Courtesy of the National Library of Medicine.\n\n"
        + ("Each picture was centred on a black square and resized."
           if args.background == "black" else
           "Each picture was centred on a square and resized, and the black around the cell was painted in the\n"
           "cell's own median colour (--background cell).")
        + " manifest.csv names the source file of each one.\n"
        + ("Only clear-cut pictures were selected (see make_cell_images.py).\n" if filtered else "Pictures were taken at random by their label (--no-filter).\n")
        + "\nThe data set is described in: Rajaraman S, Antani SK, Poostchi M, Silamut K, Hossain MA, Maude RJ, Jaeger S,\n"
        "Thoma GR. Pre-trained convolutional neural networks as feature extractors toward improved malaria parasite\n"
        "detection in thin blood smear images. PeerJ 6:e4568, 2018. https://doi.org/10.7717/peerj.4568\n"
        "\nThe data sheet states no licence for the pictures. The MIT licence of make_cell_images.py covers the tool,\n"
        "not the pictures.\n"
        "\nThis is a workshop example, not a diagnostic test.\n",
        encoding="utf-8",
    )

    print(f"\nSource: {source_name}" + ("" if filtered else "  (no filter)") + f"  background: {args.background}")
    print(f"Wrote {out.resolve()}")
    print(f"  training/  {len(train)} uninfected")
    print(f"  testing/   {len(test_normal)} uninfected, {len(test_anomaly)} parasitized")
    print(f"  samples/   {len(sample_normal)} uninfected, {len(sample_anomaly)} parasitized, {len(sample_faint)} faint")
    print("  manifest.csv, SOURCE.txt")


if __name__ == "__main__":
    sys.exit(main())
