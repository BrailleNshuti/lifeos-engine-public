"""A tiny text-only PDF writer (standard library): A4, Helvetica, word-wrapped, several pages. Handles ä ö ü ß via WinAnsi."""
import textwrap

WIDTH, HEIGHT, MARGIN, LEAD, SIZE, WRAP = 595, 842, 56, 15, 11, 86


def _esc(text):
    data = text.encode("cp1252", "replace")
    return data.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


def _lines(title, lines):
    out = [("B", part) for part in textwrap.wrap(title, 60) or [""]] + [("F", "")]
    for line in lines:
        out += [("F", part) for part in (textwrap.wrap(line, WRAP) or [""])]
    return out


def _pages(items):
    per = (HEIGHT - 2 * MARGIN) // LEAD
    return [items[i:i + per] for i in range(0, len(items), per)] or [[]]


def _stream(page):
    ops = [b"BT", b"%d TL" % LEAD, b"%d %d Td" % (MARGIN, HEIGHT - MARGIN)]
    for kind, text in page:
        ops += [b"/%s %d Tf" % (b"F2" if kind == "B" else b"F1", SIZE + 4 if kind == "B" else SIZE), b"(" + _esc(text) + b") '"]
    return b"\n".join(ops + [b"ET"])


def build(title, lines):
    pages = _pages(_lines(title, lines))
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", None,
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>"]
    kids = []
    for page in pages:
        number = len(objs) + 1
        kids.append(b"%d 0 R" % number)
        objs.append(b"<< /Type /Page\n/Parent 2 0 R /MediaBox [0 0 %d %d] /Contents %d 0 R "
                    b"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> >>" % (WIDTH, HEIGHT, number + 1))
        body = _stream(page)
        objs.append(b"<< /Length %d >>\nstream\n" % len(body) + body + b"\nendstream")
    objs[1] = b"<< /Type /Pages /Kids [" + b" ".join(kids) + b"] /Count %d >>" % len(kids)
    out, offsets = bytearray(b"%PDF-1.4\n"), []
    for number, obj in enumerate(objs, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number + obj + b"\nendobj\n"
    start = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    out += b"".join(b"%010d 00000 n \n" % o for o in offsets)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, start)
    return bytes(out)
