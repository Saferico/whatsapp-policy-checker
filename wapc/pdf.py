"""A PDF report, written with nothing but the standard library.

Why hand-rolled: the tool promises one command and no dependencies, and a
business that has just been restricted should not have to install a PDF library
to keep the evidence. So this module writes the PDF itself, and embeds a subset
of DejaVu Sans (licence in wapc/fonts/DejaVuSans-LICENSE.txt) so the report looks
the same in every language the tool speaks, Arabic included.

Arabic needs two things a naive PDF writer skips: the letters join, so each one
is replaced by its isolated, initial, medial or final form, and the text runs
right to left. Both are handled here: `shape` picks the presentation form, and
the line is laid out in visual order before it is written.
"""

from __future__ import annotations

import re
import struct
import zlib
from pathlib import Path

FONT_PATH = Path(__file__).resolve().parent / "fonts" / "DejaVuSans-subset.ttf"

# A4 in points
PAGE_W = 595.28
PAGE_H = 841.89
MARGIN = 46.0


# --------------------------------------------------------------------------
# TrueType reading: just enough for embedding
# --------------------------------------------------------------------------

class TrueType:
    """Character map, advance widths and vertical metrics from a TTF file."""

    def __init__(self, path: Path = FONT_PATH):
        self.path = Path(path)
        self.data = self.path.read_bytes()
        self.tables: dict[str, tuple[int, int]] = {}
        self._read_directory()
        self.units_per_em = self._read_head()
        self.ascent, self.descent = self._read_hhea()
        self.widths = self._read_hmtx()
        self.cmap = self._read_cmap()

    # -- table plumbing --------------------------------------------------
    def _read_directory(self) -> None:
        num_tables = struct.unpack(">H", self.data[4:6])[0]
        offset = 12
        for _ in range(num_tables):
            tag = self.data[offset:offset + 4].decode("latin-1")
            start, length = struct.unpack(">II", self.data[offset + 8:offset + 16])
            self.tables[tag] = (start, length)
            offset += 16

    def _table(self, tag: str) -> bytes:
        start, length = self.tables[tag]
        return self.data[start:start + length]

    def _read_head(self) -> int:
        head = self._table("head")
        return struct.unpack(">H", head[18:20])[0]

    def _read_hhea(self) -> tuple[int, int]:
        hhea = self._table("hhea")
        ascent, descent = struct.unpack(">hh", hhea[4:8])
        self.num_h_metrics = struct.unpack(">H", hhea[34:36])[0]
        return ascent, descent

    def _read_hmtx(self) -> list[int]:
        hmtx = self._table("hmtx")
        widths = []
        for index in range(self.num_h_metrics):
            widths.append(struct.unpack(">H", hmtx[index * 4:index * 4 + 2])[0])
        return widths

    def _read_cmap(self) -> dict[int, int]:
        cmap = self._table("cmap")
        count = struct.unpack(">H", cmap[2:4])[0]
        best: dict[int, int] = {}
        for index in range(count):
            platform, encoding, offset = struct.unpack(">HHI", cmap[4 + index * 8:12 + index * 8])
            fmt = struct.unpack(">H", cmap[offset:offset + 2])[0]
            if fmt == 4:
                best.update(self._cmap4(cmap, offset))
            elif fmt == 12:
                best.update(self._cmap12(cmap, offset))
        return best

    @staticmethod
    def _cmap4(cmap: bytes, offset: int) -> dict[int, int]:
        seg_x2 = struct.unpack(">H", cmap[offset + 6:offset + 8])[0]
        seg = seg_x2 // 2
        ends_at = offset + 14
        starts_at = ends_at + seg_x2 + 2
        deltas_at = starts_at + seg_x2
        ranges_at = deltas_at + seg_x2
        mapping: dict[int, int] = {}
        for index in range(seg):
            end = struct.unpack(">H", cmap[ends_at + index * 2:ends_at + index * 2 + 2])[0]
            start = struct.unpack(">H", cmap[starts_at + index * 2:starts_at + index * 2 + 2])[0]
            delta = struct.unpack(">h", cmap[deltas_at + index * 2:deltas_at + index * 2 + 2])[0]
            range_offset = struct.unpack(">H", cmap[ranges_at + index * 2:ranges_at + index * 2 + 2])[0]
            if start == 0xFFFF:
                continue
            for code in range(start, min(end, 0xFFFE) + 1):
                if range_offset == 0:
                    gid = (code + delta) & 0xFFFF
                else:
                    at = ranges_at + index * 2 + range_offset + (code - start) * 2
                    if at + 2 > len(cmap):
                        continue
                    gid = struct.unpack(">H", cmap[at:at + 2])[0]
                    if gid:
                        gid = (gid + delta) & 0xFFFF
                if gid:
                    mapping[code] = gid
        return mapping

    @staticmethod
    def _cmap12(cmap: bytes, offset: int) -> dict[int, int]:
        groups = struct.unpack(">I", cmap[offset + 12:offset + 16])[0]
        mapping: dict[int, int] = {}
        at = offset + 16
        for _ in range(groups):
            start, end, gid = struct.unpack(">III", cmap[at:at + 12])
            at += 12
            for code in range(start, min(end, start + 0xFFFF) + 1):
                mapping[code] = gid + (code - start)
        return mapping

    # -- what the writer needs -------------------------------------------
    def gid(self, char: str) -> int:
        return self.cmap.get(ord(char), 0)

    def advance(self, gid: int) -> int:
        """Glyph width in 1000ths of an em."""
        if not self.widths:
            return 500
        width = self.widths[gid] if gid < len(self.widths) else self.widths[-1]
        return round(width * 1000 / self.units_per_em)

    def char_width(self, char: str) -> int:
        """Advance of one character, cached: wrapping measures the same letters millions of times."""
        cache = self.__dict__.setdefault("_char_widths", {})
        width = cache.get(char)
        if width is None:
            width = cache[char] = self.advance(self.gid(char))
        return width

    def text_width(self, text: str, size: float) -> float:
        return sum(self.char_width(char) for char in text) * size / 1000.0


# --------------------------------------------------------------------------
# Arabic: joining forms, and right-to-left order
# --------------------------------------------------------------------------

# letter -> (isolated, final, initial, medial). Missing forms mean the letter does
# not join in that direction.
_FORMS: dict[str, tuple[str, ...]] = {
    "\u0621": ("\uFE80",),
    "\u0622": ("\uFE81", "\uFE82"),
    "\u0623": ("\uFE83", "\uFE84"),
    "\u0624": ("\uFE85", "\uFE86"),
    "\u0625": ("\uFE87", "\uFE88"),
    "\u0626": ("\uFE89", "\uFE8A", "\uFE8B", "\uFE8C"),
    "\u0627": ("\uFE8D", "\uFE8E"),
    "\u0628": ("\uFE8F", "\uFE90", "\uFE91", "\uFE92"),
    "\u0629": ("\uFE93", "\uFE94"),
    "\u062A": ("\uFE95", "\uFE96", "\uFE97", "\uFE98"),
    "\u062B": ("\uFE99", "\uFE9A", "\uFE9B", "\uFE9C"),
    "\u062C": ("\uFE9D", "\uFE9E", "\uFE9F", "\uFEA0"),
    "\u062D": ("\uFEA1", "\uFEA2", "\uFEA3", "\uFEA4"),
    "\u062E": ("\uFEA5", "\uFEA6", "\uFEA7", "\uFEA8"),
    "\u062F": ("\uFEA9", "\uFEAA"),
    "\u0630": ("\uFEAB", "\uFEAC"),
    "\u0631": ("\uFEAD", "\uFEAE"),
    "\u0632": ("\uFEAF", "\uFEB0"),
    "\u0633": ("\uFEB1", "\uFEB2", "\uFEB3", "\uFEB4"),
    "\u0634": ("\uFEB5", "\uFEB6", "\uFEB7", "\uFEB8"),
    "\u0635": ("\uFEB9", "\uFEBA", "\uFEBB", "\uFEBC"),
    "\u0636": ("\uFEBD", "\uFEBE", "\uFEBF", "\uFEC0"),
    "\u0637": ("\uFEC1", "\uFEC2", "\uFEC3", "\uFEC4"),
    "\u0638": ("\uFEC5", "\uFEC6", "\uFEC7", "\uFEC8"),
    "\u0639": ("\uFEC9", "\uFECA", "\uFECB", "\uFECC"),
    "\u063A": ("\uFECD", "\uFECE", "\uFECF", "\uFED0"),
    "\u0641": ("\uFED1", "\uFED2", "\uFED3", "\uFED4"),
    "\u0642": ("\uFED5", "\uFED6", "\uFED7", "\uFED8"),
    "\u0643": ("\uFED9", "\uFEDA", "\uFEDB", "\uFEDC"),
    "\u0644": ("\uFEDD", "\uFEDE", "\uFEDF", "\uFEE0"),
    "\u0645": ("\uFEE1", "\uFEE2", "\uFEE3", "\uFEE4"),
    "\u0646": ("\uFEE5", "\uFEE6", "\uFEE7", "\uFEE8"),
    "\u0647": ("\uFEE9", "\uFEEA", "\uFEEB", "\uFEEC"),
    "\u0648": ("\uFEED", "\uFEEE"),
    "\u0649": ("\uFEEF", "\uFEF0"),
    "\u064A": ("\uFEF1", "\uFEF2", "\uFEF3", "\uFEF4"),
}

# Letters that connect only to the letter before them (right-joining), and the
# one letter that connects to nothing (hamza).
_RIGHT_JOINING = set("\u0622\u0623\u0624\u0625\u0627\u0629\u062F\u0630\u0631\u0632\u0648\u0649")
_NON_JOINING = {"\u0621"}

_LAM_ALEF = {
    "\u0622": ("\uFEF5", "\uFEF6"),
    "\u0623": ("\uFEF7", "\uFEF8"),
    "\u0625": ("\uFEF9", "\uFEFA"),
    "\u0627": ("\uFEFB", "\uFEFC"),
}

_MARKS = set(chr(code) for code in list(range(0x064B, 0x0660)) + [0x0670, 0x0640])


def _is_arabic(char: str) -> bool:
    code = ord(char)
    return 0x0600 <= code <= 0x06FF or 0x0750 <= code <= 0x077F or 0xFB50 <= code <= 0xFDFF


def _connects_forward(char: str | None) -> bool:
    """Can this letter join the one after it? Only dual-joining letters can."""
    return bool(char) and char in _FORMS and char not in _RIGHT_JOINING and char not in _NON_JOINING


def _connects_backward(char: str | None) -> bool:
    """Can this letter join the one before it? Everything but hamza can."""
    return bool(char) and char in _FORMS and char not in _NON_JOINING


def shape(text: str) -> str:
    """Replace each Arabic letter with the joining form its neighbours call for."""
    out: list[str] = []
    chars = list(text)
    index = 0
    while index < len(chars):
        char = chars[index]
        if char in _MARKS:
            out.append(char)
            index += 1
            continue
        # lam + alef becomes one glyph
        if char == "\u0644" and index + 1 < len(chars) and chars[index + 1] in _LAM_ALEF:
            joins_before = _connects_forward(_previous_letter(chars, index))
            out.append(_LAM_ALEF[chars[index + 1]][1 if joins_before else 0])
            index += 2
            continue
        forms = _FORMS.get(char)
        if not forms:
            out.append(char)
            index += 1
            continue
        previous = _previous_letter(chars, index)
        following = _next_letter(chars, index)
        joins_before = _connects_forward(previous) and char not in _NON_JOINING
        joins_after = _connects_backward(following) and char not in _RIGHT_JOINING and char not in _NON_JOINING
        if len(forms) == 1:
            form = forms[0]
        elif joins_before and joins_after and len(forms) == 4:
            form = forms[3]
        elif joins_before and len(forms) >= 2:
            form = forms[1]
        elif joins_after and len(forms) >= 3:
            form = forms[2]
        else:
            form = forms[0]
        out.append(form)
        index += 1
    return "".join(out)


def _previous_letter(chars: list[str], index: int) -> str | None:
    for back in range(index - 1, -1, -1):
        if chars[back] not in _MARKS:
            return chars[back]
    return None


def _next_letter(chars: list[str], index: int) -> str | None:
    for ahead in range(index + 1, len(chars)):
        if chars[ahead] not in _MARKS:
            return chars[ahead]
    return None


_DIGITS = re.compile(r"[0-9\u0660-\u0669\u06F0-\u06F9]+")


def _reverse_keep_digits(word: str) -> str:
    """Reverse a word, then put every run of digits back in reading order."""
    reversed_word = word[::-1]
    pieces: list[str] = []
    last = 0
    for match in _DIGITS.finditer(reversed_word):
        pieces.append(reversed_word[last:match.start()])
        pieces.append(match.group(0)[::-1])
        last = match.end()
    pieces.append(reversed_word[last:])
    return "".join(pieces)


def _tokens(text: str) -> list[str]:
    return [token for token in text.split(" ") if token != ""]


def visual(text: str, rtl_paragraph: bool = False) -> str:
    """The line in the order it has to be drawn.

    Words are grouped into Arabic runs and everything else. An Arabic run is
    shaped and its words are reversed; a right-to-left paragraph also reverses
    the order of the runs, while a left-to-right paragraph keeps them where they
    are, so an Arabic quote inside an English sentence still reads correctly.
    """
    tokens = _tokens(text)
    if not tokens:
        return text
    runs: list[tuple[bool, list[str]]] = []
    for token in tokens:
        arabic = any(_is_arabic(char) for char in token)
        if runs and runs[-1][0] == arabic:
            runs[-1][1].append(token)
        else:
            runs.append((arabic, [token]))
    rendered: list[tuple[bool, str]] = []
    for arabic, words in runs:
        if arabic:
            rendered.append((True, " ".join(_reverse_keep_digits(shape(word)) for word in reversed(words))))
        else:
            rendered.append((False, " ".join(words)))
    if rtl_paragraph:
        rendered.reverse()
    return " ".join(chunk for _, chunk in rendered)


# --------------------------------------------------------------------------
# The document
# --------------------------------------------------------------------------

class PDF:
    """A small page writer: text, rules and boxes, in one embedded font."""

    def __init__(self, font: TrueType | None = None):
        self.font = font or TrueType()
        self.pages: list[list[str]] = []
        self._ops: list[str] = []
        self.y = PAGE_H - MARGIN

    # -- page handling ---------------------------------------------------
    def new_page(self) -> None:
        self.flush()
        self.pages.append(self._ops)
        self._ops = []
        self.y = PAGE_H - MARGIN

    def flush(self) -> None:
        if self._ops:
            self.pages.append(self._ops)
            self._ops = []

    def space(self, points: float) -> None:
        self.y -= points

    def ensure(self, needed: float) -> None:
        if self.y - needed < MARGIN:
            self.new_page()

    # -- drawing ---------------------------------------------------------
    def _encode(self, text: str) -> str:
        return "".join(f"{self.font.gid(char):04X}" for char in text)

    def text(self, x: float, y: float, text: str, size: float = 10.0,
             color: tuple[float, float, float] = (0.1, 0.1, 0.1), rtl: bool = False) -> float:
        """Draw one line at (x, y) from the left, or from the right when rtl."""
        if not text:
            return x
        content = visual(text, rtl_paragraph=rtl)
        width = self.font.text_width(content, size)
        start = x - width if rtl else x
        red, green, blue = color
        self._ops.append(f"{red:.3f} {green:.3f} {blue:.3f} rg")
        self._ops.append("BT")
        self._ops.append(f"/F1 {size:.2f} Tf")
        self._ops.append(f"1 0 0 1 {start:.2f} {y:.2f} Tm")
        self._ops.append(f"<{self._encode(content)}> Tj")
        self._ops.append("ET")
        return start + width

    def wrap(self, text: str, size: float, width: float, rtl: bool = False) -> list[str]:
        """Break a paragraph into lines that fit the width."""
        # Widths add up, so measure each word once instead of re-measuring the whole line
        # for every word (that was quadratic in the paragraph length).
        words = (text or "").split()
        lines: list[str] = []
        current = ""
        current_width = 0.0
        space = self.font.text_width(" ", size)
        for word in words:
            word_width = self.font.text_width(word, size)
            if not current:
                current, current_width = word, word_width
            elif current_width + space + word_width <= width:
                current = f"{current} {word}"
                current_width += space + word_width
            else:
                lines.append(current)
                current, current_width = word, word_width
        if current:
            lines.append(current)
        return lines or [""]

    def paragraph(self, text: str, size: float = 10.0, width: float | None = None,
                  color: tuple[float, float, float] = (0.15, 0.15, 0.15),
                  leading: float = 1.45, rtl: bool = False, x: float | None = None) -> None:
        width = width or (PAGE_W - 2 * MARGIN)
        left = x if x is not None else MARGIN
        for line in self.wrap(text, size, width, rtl):
            self.ensure(size * leading)
            self.y -= size * leading
            if rtl:
                self.text(left + width, self.y, line, size, color, rtl=True)
            else:
                self.text(left, self.y, line, size, color)

    def rule(self, color: tuple[float, float, float] = (0.85, 0.87, 0.9), width: float = 0.7) -> None:
        self.ensure(8)
        self.y -= 4
        red, green, blue = color
        self._ops.append(f"{red:.3f} {green:.3f} {blue:.3f} RG")
        self._ops.append(f"{width:.2f} w")
        self._ops.append(f"{MARGIN:.2f} {self.y:.2f} m {PAGE_W - MARGIN:.2f} {self.y:.2f} l S")
        self.y -= 4

    def box(self, height: float, fill: tuple[float, float, float] = (0.97, 0.98, 0.99)) -> None:
        self.ensure(height)
        red, green, blue = fill
        self._ops.append(f"{red:.3f} {green:.3f} {blue:.3f} rg")
        self._ops.append(
            f"{MARGIN:.2f} {self.y - height:.2f} {PAGE_W - 2 * MARGIN:.2f} {height:.2f} re f"
        )

    # -- output ----------------------------------------------------------
    def output(self) -> bytes:
        self.flush()
        objects: list[bytes] = []

        def add(body: bytes) -> int:
            objects.append(body)
            return len(objects)

        font = self.font
        font_bytes = font.data
        compressed = zlib.compress(font_bytes, 9)
        used_gids = sorted({font.gid(chr(code)) for code in font.cmap})
        widths = " ".join(f"{gid} [{font.advance(gid)}]" for gid in used_gids if gid)

        descriptor = add(
            b"<< /Type /FontDescriptor /FontName /DejaVuSansSubset /Flags 4 "
            b"/FontBBox [-1021 -463 1793 1232] /ItalicAngle 0 /Ascent "
            + f"{font.ascent * 1000 // font.units_per_em} ".encode()
            + b"/Descent "
            + f"{font.descent * 1000 // font.units_per_em} ".encode()
            + b"/CapHeight 729 /StemV 80 /FontFile2 9999 0 R >>"
        )
        # the font file is written after the descriptor so the reference is known
        fontfile = add(
            f"<< /Length {len(compressed)} /Length1 {len(font_bytes)} /Filter /FlateDecode >>\nstream\n".encode()
            + compressed
            + b"\nendstream"
        )
        objects[descriptor - 1] = objects[descriptor - 1].replace(b"9999 0 R", f"{fontfile} 0 R".encode())

        cid = add(
            b"<< /Type /Font /Subtype /CIDFontType2 /BaseFont /DejaVuSansSubset "
            b"/CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) /Supplement 0 >> "
            + f"/FontDescriptor {descriptor} 0 R /DW 600 /W [{widths}] ".encode()
            + b"/CIDToGIDMap /Identity >>"
        )
        # Without a ToUnicode map the page renders but cannot be searched or
        # copied, which defeats the point of a document you keep.
        gid_to_char: dict[int, str] = {}
        for code, gid in font.cmap.items():
            if gid and gid not in gid_to_char:
                gid_to_char[gid] = chr(code)
        entries = [
            f"<{gid:04X}> <{''.join(f'{unit:04X}' for unit in gid_to_char[gid].encode('utf-16-be'))}>"
            for gid in sorted(gid_to_char)
        ]
        chunks = [entries[index:index + 100] for index in range(0, len(entries), 100)]
        cmap_lines = [
            "/CIDInit /ProcSet findresource begin",
            "12 dict begin",
            "begincmap",
            "/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def",
            "/CMapName /Adobe-Identity-UCS def",
            "/CMapType 2 def",
            "1 begincodespacerange",
            "<0000> <FFFF>",
            "endcodespacerange",
        ]
        for chunk in chunks:
            cmap_lines.append(f"{len(chunk)} beginbfchar")
            cmap_lines.extend(chunk)
            cmap_lines.append("endbfchar")
        cmap_lines += ["endcmap", "CMapName currentdict /CMap defineresource pop", "end", "end"]
        cmap_stream = zlib.compress("\n".join(cmap_lines).encode("ascii"), 9)
        tounicode = add(
            f"<< /Length {len(cmap_stream)} /Filter /FlateDecode >>\nstream\n".encode()
            + cmap_stream
            + b"\nendstream"
        )
        type0 = add(
            b"<< /Type /Font /Subtype /Type0 /BaseFont /DejaVuSansSubset "
            + f"/Encoding /Identity-H /DescendantFonts [{cid} 0 R] /ToUnicode {tounicode} 0 R >>".encode()
        )

        pages_id = add(b"")  # placeholder, filled once page ids are known
        page_ids: list[int] = []
        for ops in self.pages:
            stream = zlib.compress("\n".join(ops).encode("latin-1", "replace"), 9)
            content_id = add(
                f"<< /Length {len(stream)} /Filter /FlateDecode >>\nstream\n".encode()
                + stream
                + b"\nendstream"
            )
            page_ids.append(
                add(
                    b"<< /Type /Page /Parent "
                    + f"{pages_id} 0 R".encode()
                    + b" /MediaBox [0 0 "
                    + f"{PAGE_W:.2f} {PAGE_H:.2f}".encode()
                    + b"] /Resources << /Font << /F1 "
                    + f"{type0} 0 R".encode()
                    + b" >> >> /Contents "
                    + f"{content_id} 0 R".encode()
                    + b" >>"
                )
            )
        objects[pages_id - 1] = (
            b"<< /Type /Pages /Count "
            + f"{len(page_ids)}".encode()
            + b" /Kids ["
            + b" ".join(f"{pid} 0 R".encode() for pid in page_ids)
            + b"] >>"
        )
        catalog = add(b"<< /Type /Catalog /Pages " + f"{pages_id} 0 R".encode() + b" >>")

        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets: list[int] = []
        for number, body in enumerate(objects, start=1):
            offsets.append(len(out))
            out += f"{number} 0 obj\n".encode() + body + b"\nendobj\n"
        xref_at = len(out)
        out += f"xref\n0 {len(objects) + 1}\n".encode()
        out += b"0000000000 65535 f \n"
        for offset in offsets:
            out += f"{offset:010d} 00000 n \n".encode()
        out += (
            b"trailer\n<< /Size "
            + f"{len(objects) + 1}".encode()
            + b" /Root "
            + f"{catalog} 0 R".encode()
            + b" >>\nstartxref\n"
            + f"{xref_at}".encode()
            + b"\n%%EOF\n"
        )
        return bytes(out)


# --------------------------------------------------------------------------
# The report itself
# --------------------------------------------------------------------------

INK = (0.06, 0.09, 0.13)
MUTED = (0.42, 0.47, 0.53)
SEVERITY_RGB = {
    "critical": (0.71, 0.14, 0.09),
    "high": (0.71, 0.28, 0.03),
    "medium": (0.54, 0.38, 0.0),
    "low": (0.09, 0.36, 0.83),
    "none": (0.05, 0.45, 0.28),
}


def _footer(doc: PDF, page: int, total: int, lang: str, rtl: bool) -> None:
    from . import i18n, report

    y = MARGIN - 14
    doc.text(MARGIN, y, f"{report.TOOL_NAME} {report.VERSION}  ·  talkixa.com", 7.5, MUTED)
    label = f"{page}/{total}"
    doc.text(PAGE_W - MARGIN - doc.font.text_width(label, 7.5), y, label, 7.5, MUTED)


# A report a person reads; past this many findings the rest are summarised, so a
# huge paste cannot turn one request into minutes of work and a 6 MB file.
MAX_PDF_FINDINGS = 150


def render_report(result, lang: str = "en") -> bytes:
    """The full report as a PDF, in the language the caller asked for."""
    from . import i18n, policy, report

    rtl = i18n._norm(lang) in i18n.RTL
    ui = lambda key, english: i18n.ui(key, lang, english)  # noqa: E731
    width = PAGE_W - 2 * MARGIN
    left = MARGIN + (width if rtl else 0)

    doc = PDF()

    # -- header ---------------------------------------------------------
    doc.y = PAGE_H - MARGIN
    doc.text(MARGIN, doc.y, f"{report.TOOL_NAME} {report.VERSION}", 9, MUTED)
    stamp = f"{policy.POLICY_LAST_UPDATED}"
    doc.text(PAGE_W - MARGIN - doc.font.text_width(stamp, 9), doc.y, stamp, 9, MUTED)
    doc.space(18)
    doc.paragraph(ui("title", "WhatsApp policy check"), 20, width, INK, 1.2, rtl)
    if result.bot.business_name:
        doc.paragraph(result.bot.business_name, 11, width, MUTED, 1.3, rtl)
    if result.bot.source:
        doc.paragraph(result.bot.source, 8.5, width, MUTED, 1.3, rtl)
    doc.paragraph(
        f"WhatsApp Business Messaging Policy, last updated {policy.POLICY_LAST_UPDATED}: {policy.POLICY_URL}",
        8, width, MUTED, 1.4, rtl,
    )
    doc.space(6)

    # -- score and counts ----------------------------------------------
    counts = result.counts
    accent = SEVERITY_RGB.get(result.worst, SEVERITY_RGB["none"])
    doc.rule()
    score_text = f"{result.score} / 100  ·  {result.grade}"
    doc.paragraph(score_text, 26, width, accent, 1.1, rtl)
    doc.paragraph(
        "   ".join(
            f"{counts.get(key, 0)} {i18n.severity_label(key, lang, key)}"
            for key in ("critical", "high", "medium", "low")
        ),
        9.5, width, MUTED, 1.6, rtl,
    )
    doc.paragraph(i18n.risk_line(result.worst, lang, result.risk_line), 10.5, width, INK, 1.5, rtl)
    doc.space(4)
    doc.rule()

    # -- traffic facts ---------------------------------------------------
    summary = result.traffic
    if summary:
        doc.paragraph(ui("traffic", "Traffic"), 11, width, INK, 1.4, rtl)
        for label, value in report._traffic_facts(summary):
            doc.paragraph(f"{label}: {value}", 9, width, MUTED, 1.45, rtl)
        doc.space(2)

    model = result.risk_model
    if model is not None:
        doc.paragraph(ui("risk", "Risk direction (model, not a Meta verdict)"), 11, width, INK, 1.4, rtl)
        doc.paragraph(
            f"quality {model.quality}  ·  limit {model.limit}  ·  {model.direction}",
            10, width, INK, 1.45, rtl,
        )
        for name, reading in model.drivers:
            doc.paragraph(f"{name}: {reading}", 9, width, MUTED, 1.45, rtl)
        doc.paragraph(f"{model.next_tier_note} {model.caveat}", 8, width, MUTED, 1.45, rtl)
        doc.space(4)
        doc.rule()

    # -- findings --------------------------------------------------------
    if not result.findings:
        doc.paragraph(ui("no_findings", "No findings"), 12, width, SEVERITY_RGB["none"], 1.5, rtl)

    shown = result.findings[:MAX_PDF_FINDINGS]
    for finding in shown:
        clause = finding.clause_obj
        title, fix = i18n.rule_text(finding.rule_id, finding.title, finding.fix, lang)
        colour = SEVERITY_RGB.get(finding.severity, MUTED)
        doc.ensure(150)
        doc.space(10)
        doc.paragraph(f"{i18n.severity_label(finding.severity, lang, finding.severity.upper())}  ·  {title}",
                      12, width, colour, 1.35, rtl)
        doc.paragraph(f"{ui('where', 'Where')}: {finding.location}", 8.5, width, MUTED, 1.4, rtl)
        evidence = finding.evidence if len(finding.evidence) <= 800 else finding.evidence[:797] + "..."
        doc.paragraph(f"{ui('found', 'Found')}: {evidence}", 9, width, INK, 1.45, rtl)
        quote = clause.quote if len(clause.quote) <= 600 else clause.quote[:597] + "..."
        doc.paragraph(f"{ui('policy', 'Policy text')}: {quote}", 9, width, (0.25, 0.29, 0.35), 1.45, rtl)
        doc.paragraph(f"{clause.link}", 7.5, width, MUTED, 1.4, rtl)
        doc.paragraph(f"{ui('fix', 'Fix')}: {fix}", 9.5, width, INK, 1.45, rtl)
        if finding.note:
            doc.paragraph(f"{ui('note', 'Note')}: {finding.note}", 8, width, MUTED, 1.45, rtl)
        doc.rule((0.9, 0.91, 0.93))
    hidden = len(result.findings) - len(shown)
    if hidden > 0:
        doc.space(6)
        doc.paragraph(
            ui("more_findings", "{n} more findings are not printed here; the JSON and HTML reports list them all.")
            .replace("{n}", f"{hidden:,}"),
            9.5, width, MUTED, 1.45, rtl,
        )

    # -- template forecast ----------------------------------------------
    assessments = result.template_assessments[:MAX_PDF_FINDINGS]
    if assessments:
        doc.ensure(90)
        doc.space(8)
        doc.paragraph(ui("templates", "Template review forecast"), 12, width, INK, 1.4, rtl)
        for assessment in assessments:
            verdict = ui(assessment.verdict, assessment.verdict)
            doc.paragraph(
                f"{assessment.name}  ·  {assessment.declared_category} -> {assessment.predicted_category}  ·  "
                f"{verdict} {assessment.score}",
                9, width, MUTED, 1.45, rtl,
            )

    # -- disclaimer ------------------------------------------------------
    doc.space(10)
    doc.rule()
    doc.paragraph(ui("disclaimer", report.TALKIXA_LINE), 8, width, MUTED, 1.45, rtl)
    doc.paragraph(report.TALKIXA_LINE + "  " + report.TALKIXA_URL, 8, width, MUTED, 1.45, rtl)

    total = max(1, len(doc.pages) + (1 if doc._ops else 0))
    for index, ops in enumerate(doc.pages, start=1):
        doc._ops = ops
        _footer(doc, index, total, lang, rtl)
    doc.flush()
    return doc.output()
