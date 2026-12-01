"""The cockpit's app icon and web-app manifest, made with the standard library only (no image files in the repo)."""
import json
import struct
import zlib


def _chunk(kind, data):
    body = kind + data
    return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)


def icon_png(size):
    """A dark-green square with a light ring and dot (a compass), `size` pixels wide."""
    c, rows = (size - 1) / 2, []
    for y in range(size):
        row = bytearray([0])
        for x in range(size):
            d = ((x - c) ** 2 + (y - c) ** 2) ** 0.5 / size
            if d < 0.07:
                rgb = (242, 193, 78)            # gold centre
            elif 0.30 < d < 0.36:
                rgb = (238, 245, 240)           # light ring
            else:
                t = (x + y) / (2 * size)
                rgb = (int(23 + 24 * t), int(48 + 40 * t), int(42 + 30 * t))
            row += bytes(rgb)
        rows.append(bytes(row))
    header = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", header) + _chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + _chunk(b"IEND", b"")


def manifest_json():
    icons = [{"src": f"/icon-{n}.png", "sizes": f"{n}x{n}", "type": "image/png"} for n in (192, 512)]
    return json.dumps({"name": "LifeOS", "short_name": "LifeOS", "start_url": "/", "scope": "/", "display": "standalone",
                       "background_color": "#14201C", "theme_color": "#1B2821", "icons": icons})
