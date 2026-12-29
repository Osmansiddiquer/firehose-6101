"""Loading, saving and showing pictures, so your lab can be plain Python.

An image is a dictionary:
    {"height": 2, "width": 3, "pixels": [0, 50, 100, 150, 200, 250]}
Gray pixels are whole numbers from 0 (black) to 255 (white). Color pixels are
(red, green, blue) tuples of such numbers.
"""
import os
import struct
import zlib

DISPLAY = None  # the site sets this to show pictures on the page
SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _read_png(data, name):
    if not data.startswith(SIGNATURE):
        raise ValueError(f"{name} is not a PNG file. Convert it to PNG first.")
    at, packed = 8, b""
    while at < len(data):
        length, kind = struct.unpack(">I4s", data[at:at + 8])
        body = data[at + 8:at + 8 + length]
        if kind == b"IHDR":
            width, height, depth, color, _, _, interlaced = struct.unpack(">IIBBBBB", body)
        elif kind == b"IDAT":
            packed += body
        at += length + 12
    channels = {0: 1, 2: 3, 4: 2, 6: 4}.get(color)
    if depth != 8 or interlaced or channels is None:
        raise ValueError(f"{name} uses a kind of PNG this kit cannot read. Save it again as a plain 8-bit PNG.")
    raw, stride = zlib.decompress(packed), width * channels
    above, rows = bytearray(stride), []
    for start in range(0, height * (stride + 1), stride + 1):
        method, row = raw[start], bytearray(raw[start + 1:start + 1 + stride])
        for i in range(stride):
            left = row[i - channels] if i >= channels else 0
            up = above[i]
            corner = above[i - channels] if i >= channels else 0
            if method == 1:
                guess = left
            elif method == 2:
                guess = up
            elif method == 3:
                guess = (left + up) // 2
            elif method == 4:
                base = left + up - corner
                guess = min((left, up, corner), key=lambda v: abs(base - v))
            else:
                break
            row[i] = (row[i] + guess) & 255
        rows.append(row)
        above = row
    return width, height, channels, b"".join(rows)


def load_color(path):
    """Read a PNG file as a color image."""
    with open(path, "rb") as file:
        width, height, channels, flat = _read_png(file.read(), path)
    if channels < 3:
        pixels = [(v, v, v) for v in flat[::channels]]
    else:
        pixels = list(zip(flat[::channels], flat[1::channels], flat[2::channels]))
    return {"height": height, "width": width, "pixels": pixels}


def load_gray(path):
    """Read a PNG file as a gray image. Colors are turned into brightness."""
    image = load_color(path)
    image["pixels"] = [round(0.299 * r + 0.587 * g + 0.114 * b) for r, g, b in image["pixels"]]
    return image


def to_png(image):
    """Return the bytes of a PNG file for a gray or color image."""
    height, width, pixels = image["height"], image["width"], image["pixels"]
    if len(pixels) != height * width:
        raise ValueError(f"A {height} by {width} image needs {height * width} pixels, but this one has {len(pixels)}.")
    color = bool(pixels) and isinstance(pixels[0], tuple)
    flat = [v for pixel in pixels for v in pixel] if color else pixels
    for i, value in enumerate(flat):
        if not isinstance(value, int) or not 0 <= value <= 255:
            raise ValueError(f"Pixel {i // 3 if color else i} holds {value!r}. Pixels must be whole numbers from 0 to 255.")
    stride = width * (3 if color else 1)
    raw = b"".join(b"\0" + bytes(flat[i * stride:(i + 1) * stride]) for i in range(height))

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    header = struct.pack(">IIBBBBB", width, height, 8, 2 if color else 0, 0, 0, 0)
    return SIGNATURE + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


def save(image, path):
    """Write an image to a PNG file."""
    with open(path, "wb") as file:
        file.write(to_png(image))


def show(image, label="picture"):
    """Show an image on the page, or save it in output/ on your computer."""
    data = to_png(image)
    if DISPLAY:
        DISPLAY(data, str(label))
        return
    os.makedirs("output", exist_ok=True)
    path = os.path.join("output", "".join(c if c.isalnum() else "_" for c in str(label)) + ".png")
    with open(path, "wb") as file:
        file.write(data)
    print("Saved", path)
