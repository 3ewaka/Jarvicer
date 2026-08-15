import math
import struct
import sys
import zlib
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent.parent / "assets"

SIZE = 64
CENTER = 32
RADIUS = 29
RING_WIDTH = 3

COLOR_BG = (15, 20, 40)
COLOR_RING = (0, 229, 255)
COLOR_LETTERS = (77, 159, 255)
TRANSPARENT = (0, 0, 0, 0)

LETTERS = {
    "J": [
        "11111",
        "00100",
        "00100",
        "00100",
        "00100",
        "00100",
        "01110",
    ],
    "v": [
        "10001",
        "10001",
        "10001",
        "10001",
        "01010",
        "01010",
        "00100",
    ],
    "r": [
        "11100",
        "10000",
        "10000",
        "10000",
        "10000",
        "10000",
        "10000",
    ],
}


def lerp(a, b, t):
    return int(a + (b - a) * t)


def blend_pixel(dst, src, alpha):
    if alpha <= 0:
        return dst
    if alpha >= 255:
        return src
    r = lerp(dst[0], src[0], alpha / 255)
    g = lerp(dst[1], src[1], alpha / 255)
    b = lerp(dst[2], src[2], alpha / 255)
    a = lerp(dst[3], src[3], alpha / 255)
    return (r, g, b, int(a))


def ring_pixel(x, y):
    dist = math.sqrt((x + 0.5 - CENTER) ** 2 + (y + 0.5 - CENTER) ** 2)
    outer = RADIUS + 0.5
    inner = RADIUS - RING_WIDTH - 0.5

    if dist > outer + 1:
        return TRANSPARENT
    if dist >= inner - 1:
        t = min(max((outer - dist), 0), 1)
        if dist > outer:
            return blend_pixel(TRANSPARENT, COLOR_RING + (255,), int(t * 255))
        if dist < inner:
            return blend_pixel(COLOR_BG + (255,), COLOR_RING + (255,), int((inner - dist) * 255))
        return COLOR_RING + (255,)
    return COLOR_BG + (255,)


def build_canvas():
    canvas = [[TRANSPARENT for _ in range(SIZE)] for _ in range(SIZE)]
    for y in range(SIZE):
        for x in range(SIZE):
            canvas[y][x] = ring_pixel(x, y)
    return canvas


def paint_letters(canvas, scale=2, gap=1):
    text = "Jvr"
    char_w = 5
    char_h = 7
    total_w = len(text) * (char_w + gap) - gap
    x0 = (SIZE - total_w * scale) // 2
    y0 = (SIZE - char_h * scale) // 2

    x_cursor = x0
    for char in text:
        bitmap = LETTERS[char]
        for by, row in enumerate(bitmap):
            for bx, cell in enumerate(row):
                if cell != "1":
                    continue
                for sy in range(scale):
                    for sx in range(scale):
                        px = x_cursor + bx * scale + sx
                        py = y0 + by * scale + sy
                        if 0 <= px < SIZE and 0 <= py < SIZE:
                            canvas[py][px] = COLOR_LETTERS + (255,)
        x_cursor += (char_w + gap) * scale


def png_chunk(tag, data):
    crc = zlib.crc32(tag + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)


def to_png(canvas):
    raw = bytearray()
    for y in range(SIZE):
        raw.append(0)
        for x in range(SIZE):
            raw.extend(canvas[y][x])
    png = b"\x89PNG\r\n\x1a\n"
    png += png_chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 6, 0, 0, 0))
    png += png_chunk(b"IDAT", zlib.compress(bytes(raw)))
    png += png_chunk(b"IEND", b"")
    return png


def to_ico(png_data):
    header = struct.pack("<HHH", 0, 1, 1)
    entry = struct.pack("<BBBBHHII", SIZE % 256, SIZE % 256, 0, 0, 1, 32, len(png_data), 22)
    return header + entry + png_data


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    canvas = build_canvas()
    paint_letters(canvas)

    png_data = to_png(canvas)
    (OUT_DIR / "logo.png").write_bytes(png_data)
    (OUT_DIR / "logo.ico").write_bytes(to_ico(png_data))

    print("Logo saved to", OUT_DIR)


if __name__ == "__main__":
    sys.exit(main())
