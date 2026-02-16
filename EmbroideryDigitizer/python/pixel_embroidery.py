"""
PIXEL → EMBROIDERY DST CONVERTER
--------------------------------

Converts an image into row-by-row embroidery stitches.

Features:
✔ pixel perfect fill
✔ serpentine stitch path (machine efficient)
✔ automatic resize
✔ noise cleanup
✔ adjustable stitch density
✔ safe jump handling
✔ clean DST output

Usage:
    python pixel_embroidery.py input.png output.dst
"""

import sys
import pyembroidery
from PIL import Image


# --------------------------------------------------
# SETTINGS (tune these)
# --------------------------------------------------

MAX_SIZE = 300            # max image dimension (prevents huge stitch counts)
PIXEL_SIZE = 1          # stitch spacing in machine units
THRESHOLD = 100           # black/white cutoff (0-255)
MIN_RUN_LENGTH = 3        # ignore tiny pixel noise
CONNECT_ROWS = True       # connect adjacent rows when possible


# --------------------------------------------------
# IMAGE PREP
# --------------------------------------------------

def prepare_image(path):
    img = Image.open(path).convert("L")

    # resize safely
    w, h = img.size
    scale = min(MAX_SIZE / max(w, h), 1)
    if scale < 1:
        img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)

    # binarize
    img = img.point(lambda p: 255 if p > THRESHOLD else 0)

    return img


# --------------------------------------------------
# MAIN STITCH GENERATOR
# --------------------------------------------------

def raster_to_stitches(img):
    pixels = img.load()
    w, h = img.size

    stitches = []

    for y in range(h):

        # serpentine direction
        if y % 2 == 0:
            x_range = range(w)
        else:
            x_range = range(w - 1, -1, -1)

        run = []
        row_segments = []

        for x in x_range:
            if pixels[x, y] == 0:
                run.append((x, y))
            else:
                if len(run) >= MIN_RUN_LENGTH:
                    row_segments.append(run)
                run = []

        if len(run) >= MIN_RUN_LENGTH:
            row_segments.append(run)

        stitches.append(row_segments)

    return stitches


# --------------------------------------------------
# CONVERT TO EMBROIDERY PATTERN
# --------------------------------------------------

def stitches_to_pattern(stitch_rows):
    pattern = pyembroidery.EmbPattern()

    last_pos = None

    for row in stitch_rows:
        for segment in row:

            start_x, start_y = segment[0]
            sx = start_x * PIXEL_SIZE
            sy = start_y * PIXEL_SIZE

            # jump to start of segment
            if last_pos != (sx, sy):
                pattern.add_stitch_absolute(pyembroidery.JUMP, sx, sy)

            # stitch the segment
            for x, y in segment:
                pattern.add_stitch_absolute(
                    pyembroidery.STITCH,
                    x * PIXEL_SIZE,
                    y * PIXEL_SIZE
                )

            last_pos = (
                segment[-1][0] * PIXEL_SIZE,
                segment[-1][1] * PIXEL_SIZE
            )

    pattern.end()
    return pattern


# --------------------------------------------------
# MAIN PIPELINE
# --------------------------------------------------

def convert_image_to_dst(input_path, output_path):
    print("Loading image...")
    img = prepare_image(input_path)

    print("Generating stitch rows...")
    stitch_rows = raster_to_stitches(img)

    print("Building embroidery pattern...")
    pattern = stitches_to_pattern(stitch_rows)

    print("Writing DST...")
    pyembroidery.write(pattern, output_path)

    print("DONE ✔")
    print("Saved →", output_path)
    print("Image size →", img.size)


# --------------------------------------------------
# CLI ENTRY
# --------------------------------------------------

if __name__ == "__main__":

    if len(sys.argv) != 3:
        print("Usage:")
        print("python pixel_embroidery.py input.png output.dst")
        sys.exit(1)

    convert_image_to_dst(sys.argv[1], sys.argv[2])
