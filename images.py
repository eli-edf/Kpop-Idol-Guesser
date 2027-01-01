"""Load local idol photos and turn them into small terminal pictures.

The photos are stored as PNG files in the images folder. This module reads
them with Python's standard library only, then draws them with ANSI colors
using the upper-half block character. That gives a small photo with two
pixels per character cell.
"""

import os
import struct
import unicodedata
import zlib

# Images live next to the code so they work without an internet connection.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IMAGE_DIR = os.path.join(BASE_DIR, "images")

# Cache decoded and rendered images so reprinting history stays fast.
_image_cache = {}


def slugify(name):
    """Turn an idol name into a simple file name, e.g. D.O. -> d-o."""
    # Remove accents first so Rosé becomes rose.
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii")
    slug = "".join(char.lower() if char.isalnum() else "-" for char in plain)
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug.strip("-")


def image_path(idol):
    """Return the local image path for an idol."""
    return os.path.join(IMAGE_DIR, slugify(idol["name"]) + ".png")


def _paeth(a, b, c):
    """Paeth predictor used by the PNG filter step."""
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def load_png(path):
    """Read a basic 8-bit PNG and return (width, height, rows of RGB values).

    Only the PNG features used by our small photos are supported. That keeps
    the decoder short and easy to follow.
    """
    with open(path, "rb") as image_file:
        data = image_file.read()

    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("not a PNG file")

    width = height = bit_depth = color_type = interlace = None
    palette = []
    compressed_parts = []
    position = 8

    # Walk through the PNG chunks.
    while position < len(data):
        length = struct.unpack(">I", data[position:position + 4])[0]
        chunk_type = data[position + 4:position + 8]
        chunk_data = data[position + 8:position + 8 + length]
        position += 12 + length

        if chunk_type == b"IHDR":
            width, height, bit_depth, color_type, _, _, interlace = struct.unpack(
                ">IIBBBBB", chunk_data
            )
        elif chunk_type == b"PLTE":
            palette = [
                tuple(chunk_data[index:index + 3])
                for index in range(0, len(chunk_data), 3)
            ]
        elif chunk_type == b"IDAT":
            compressed_parts.append(chunk_data)
        elif chunk_type == b"IEND":
            break

    if bit_depth != 8 or interlace != 0:
        raise ValueError("unsupported PNG format")

    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color_type]
    row_size = width * channels
    raw = zlib.decompress(b"".join(compressed_parts))

    rows = []
    previous = bytearray(row_size)
    offset = 0

    # Undo the filter for every scanline. This is the standard PNG filter set.
    for _ in range(height):
        filter_type = raw[offset]
        offset += 1
        row = bytearray(raw[offset:offset + row_size])
        offset += row_size

        if filter_type == 1:
            for index in range(row_size):
                left = row[index - channels] if index >= channels else 0
                row[index] = (row[index] + left) & 0xFF
        elif filter_type == 2:
            for index in range(row_size):
                row[index] = (row[index] + previous[index]) & 0xFF
        elif filter_type == 3:
            for index in range(row_size):
                left = row[index - channels] if index >= channels else 0
                row[index] = (row[index] + ((left + previous[index]) // 2)) & 0xFF
        elif filter_type == 4:
            for index in range(row_size):
                left = row[index - channels] if index >= channels else 0
                up = previous[index]
                upper_left = previous[index - channels] if index >= channels else 0
                row[index] = (row[index] + _paeth(left, up, upper_left)) & 0xFF
        elif filter_type != 0:
            raise ValueError("unsupported PNG filter")

        # Convert every pixel in this row to simple RGB values.
        pixels = []
        if color_type == 2:
            for x in range(width):
                index = x * 3
                pixels.append((row[index], row[index + 1], row[index + 2]))
        elif color_type == 6:
            for x in range(width):
                index = x * 4
                pixels.append((row[index], row[index + 1], row[index + 2]))
        elif color_type == 0:
            for x in range(width):
                value = row[x]
                pixels.append((value, value, value))
        elif color_type == 4:
            for x in range(width):
                value = row[x * 2]
                pixels.append((value, value, value))
        elif color_type == 3:
            for x in range(width):
                index = row[x]
                pixels.append(palette[index] if index < len(palette) else (0, 0, 0))

        rows.append(pixels)
        previous = row

    return width, height, rows


def _sample(rows, source_width, source_height, x, y, target_width, target_height):
    """Pick the nearest pixel when shrinking the photo."""
    source_x = min(source_width - 1, int(x * source_width / target_width))
    source_y = min(source_height - 1, int(y * source_height / target_height))
    return rows[source_y][source_x]


def render_image(path, width=30, color=True):
    """Return a list of text lines that show the image in the terminal."""
    cache_key = (path, width, color)
    if cache_key in _image_cache:
        return _image_cache[cache_key]

    if not os.path.exists(path):
        return None

    try:
        source_width, source_height, rows = load_png(path)
    except (OSError, ValueError, struct.error, zlib.error):
        return None

    # A terminal cell is about twice as tall as it is wide. The upper-half
    # block puts two vertical pixels in one cell, so the target pixel height
    # should match the photo's aspect ratio.
    target_width = max(8, int(width))
    target_height = max(2, round(target_width * source_height / source_width))
    if target_height % 2:
        target_height += 1

    lines = []
    if color:
        for y in range(0, target_height, 2):
            parts = []
            for x in range(target_width):
                top = _sample(
                    rows, source_width, source_height,
                    x, y, target_width, target_height,
                )
                bottom = _sample(
                    rows, source_width, source_height,
                    x, y + 1, target_width, target_height,
                )
                # Foreground = top pixel, background = bottom pixel.
                parts.append(
                    f"\x1b[38;2;{top[0]};{top[1]};{top[2]}m"
                    f"\x1b[48;2;{bottom[0]};{bottom[1]};{bottom[2]}m\u2580"
                )
            parts.append("\x1b[0m")
            lines.append("".join(parts))
    else:
        # A simple grayscale fallback for places where ANSI color is off.
        shades = " .:-=+*#%@"
        for y in range(0, target_height, 2):
            line = []
            for x in range(target_width):
                pixel = _sample(
                    rows, source_width, source_height,
                    x, y, target_width, target_height,
                )
                brightness = (pixel[0] * 299 + pixel[1] * 587 + pixel[2] * 114) // 1000
                line.append(shades[brightness * (len(shades) - 1) // 255])
            lines.append("".join(line))

    _image_cache[cache_key] = lines
    return lines


def render_idol_image(idol, width=30, color=True):
    """Return the rendered photo for an idol, or None when it is missing."""
    return render_image(image_path(idol), width=width, color=color)
