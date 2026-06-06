"""
Core ASCII art conversion engine.

Converts PIL images (and by extension video frames) into ASCII text,
with support for multiple character sets, color modes, edge detection,
and Braille ultra-HD rendering.
"""

from __future__ import annotations

import io
import sys
from dataclasses import dataclass, field

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from charsets import get_charset
from color import fg, RESET


# ---------------------------------------------------------------------------
# Data containers
# ---------------------------------------------------------------------------

@dataclass
class AsciiResult:
    """Holds the output of a conversion."""
    plain_text: str          # raw characters, no escape codes
    colored_text: str        # characters wrapped in ANSI color codes
    width: int               # columns
    height: int              # rows
    charset_name: str
    color_mode: str
    source_size: tuple[int, int] = (0, 0)

    @property
    def text(self) -> str:
        """Return colored text when available, plain otherwise."""
        return self.colored_text if self.colored_text else self.plain_text


# ---------------------------------------------------------------------------
# Edge detection (Sobel filter)
# ---------------------------------------------------------------------------

def _sobel_edge_detect(gray: np.ndarray) -> np.ndarray:
    """Apply a Sobel edge-detection filter and return the edge magnitude.

    Edge detection finds the *boundaries* between regions of different
    brightness.  The result highlights contours and outlines — similar to
    a pencil sketch — rather than tonal information.

    Parameters
    ----------
    gray : np.ndarray
        2-D array of uint8 grayscale pixel values.

    Returns
    -------
    np.ndarray
        Edge-magnitude image, normalized to 0–255, same shape as *gray*.
    """
    g = gray.astype(np.float64)
    padded = np.pad(g, 1, mode="edge")

    # Horizontal gradient (Sobel Gx)
    gx = (
        -1 * padded[:-2, :-2] + 1 * padded[:-2, 2:]
        + -2 * padded[1:-1, :-2] + 2 * padded[1:-1, 2:]
        + -1 * padded[2:, :-2] + 1 * padded[2:, 2:]
    )
    # Vertical gradient (Sobel Gy)
    gy = (
        -1 * padded[:-2, :-2] + -2 * padded[:-2, 1:-1] + -1 * padded[:-2, 2:]
        + 1 * padded[2:, :-2] + 2 * padded[2:, 1:-1] + 1 * padded[2:, 2:]
    )

    magnitude = np.sqrt(gx ** 2 + gy ** 2)

    # Normalize to 0–255
    mag_max = magnitude.max()
    if mag_max > 0:
        magnitude = magnitude / mag_max * 255
    return magnitude.astype(np.uint8)


# ---------------------------------------------------------------------------
# Braille rendering helpers
# ---------------------------------------------------------------------------

# Braille dot bit positions inside a 2×4 cell:
#   col-0   col-1
#  bit 0   bit 3   row 0
#  bit 1   bit 4   row 1
#  bit 2   bit 5   row 2
#  bit 6   bit 7   row 3
_BRAILLE_BASE = 0x2800
_DOT_MAP = [
    # (row_offset, col_offset, bit)
    (0, 0, 0x01),
    (1, 0, 0x02),
    (2, 0, 0x04),
    (3, 0, 0x40),
    (0, 1, 0x08),
    (1, 1, 0x10),
    (2, 1, 0x20),
    (3, 1, 0x80),
]


# ---------------------------------------------------------------------------
# Main converter
# ---------------------------------------------------------------------------

class AsciiConverter:
    """Converts images to ASCII art.

    Parameters
    ----------
    width : int
        Target width in terminal columns (default 80).
    charset : str
        Key of the character set to use (see ``charsets.py``).
    color_mode : str
        ``"none"``, ``"256"``, or ``"truecolor"``.
    invert : bool
        Swap light ↔ dark mapping.
    edge_detect : bool
        Apply Sobel edge detection before rendering.
    braille : bool
        Use true Braille dot-matrix rendering (overrides *charset*).
    braille_threshold : int
        Brightness threshold (0–255) for Braille dot activation.
    """

    def __init__(
        self,
        width: int = 80,
        charset: str = "classic",
        color_mode: str = "none",
        invert: bool = False,
        edge_detect: bool = False,
        braille: bool = False,
        braille_threshold: int = 128,
    ):
        self.width = width
        self.charset = charset
        self.color_mode = color_mode
        self.invert = invert
        self.edge_detect = edge_detect
        self.braille = braille
        self.braille_threshold = braille_threshold

    # ----- public API -----

    def convert_image(self, path: str) -> AsciiResult:
        """Load an image from *path* and convert it to ASCII art."""
        img = Image.open(path).convert("RGB")
        return self._convert_pil(img, source_path=path)

    def convert_frame(self, frame: np.ndarray) -> str:
        """Convert an OpenCV BGR frame to a colored ASCII string.

        This is the fast path used during video playback.
        """
        rgb = frame[:, :, ::-1]  # BGR → RGB
        img = Image.fromarray(rgb)
        result = self._convert_pil(img)
        return result.text

    # ----- internals -----

    def _resize(self, img: Image.Image) -> Image.Image:
        """Resize *img* for terminal output, preserving aspect ratio.

        Terminal characters are roughly twice as tall as they are wide,
        so we halve the effective height to compensate.
        """
        aspect = img.height / img.width
        if self.braille:
            # Braille packs 2 cols × 4 rows per character cell
            new_w = self.width * 2
            new_h = int(aspect * new_w * 0.55)
            # Round to multiples for clean tiling
            new_h = max(((new_h + 3) // 4) * 4, 4)
        else:
            new_w = self.width
            new_h = max(int(aspect * new_w * 0.55), 1)
        return img.resize((new_w, new_h), Image.LANCZOS)

    def _convert_pil(self, img: Image.Image, source_path: str | None = None) -> AsciiResult:
        source_size = img.size
        img = self._resize(img)

        rgb_arr = np.array(img)
        gray_arr = np.array(img.convert("L"))

        if self.edge_detect:
            gray_arr = _sobel_edge_detect(gray_arr)

        if self.invert:
            gray_arr = 255 - gray_arr

        if self.braille:
            plain, colored = self._render_braille(gray_arr, rgb_arr)
        else:
            plain, colored = self._render_standard(gray_arr, rgb_arr)

        return AsciiResult(
            plain_text=plain,
            colored_text=colored,
            width=self.width,
            height=plain.count("\n") + 1,
            charset_name=("braille_hd" if self.braille else self.charset),
            color_mode=self.color_mode,
            source_size=source_size,
        )

    # ---- standard character rendering ----

    def _render_standard(
        self, gray: np.ndarray, rgb: np.ndarray
    ) -> tuple[str, str]:
        """Map each pixel to a character from the active charset.

        The plain-text path is fully vectorized via NumPy — no Python
        loops over individual pixels.
        """
        chars = get_charset(self.charset)
        n = len(chars)

        # Vectorized index computation
        indices = (gray.astype(np.float64) / 256 * n).astype(int)
        indices = np.clip(indices, 0, n - 1)

        # Fully vectorized plain-text generation (no inner Python loop)
        chars_arr = np.array(list(chars))
        char_matrix = chars_arr[indices]
        plain_lines = ["".join(row) for row in char_matrix]

        has_color = self.color_mode != "none"
        if not has_color:
            plain = "\n".join(plain_lines)
            return plain, plain

        # Optimized color path: only emit escape code when color changes
        color_lines: list[str] = []
        for y in range(gray.shape[0]):
            parts: list[str] = []
            prev_code = ""
            for x in range(gray.shape[1]):
                r, g, b = int(rgb[y, x, 0]), int(rgb[y, x, 1]), int(rgb[y, x, 2])
                code = fg(r, g, b, self.color_mode)
                if code != prev_code:
                    parts.append(code)
                    prev_code = code
                parts.append(chars_arr[indices[y, x]])
            parts.append(RESET)
            color_lines.append("".join(parts))

        plain = "\n".join(plain_lines)
        colored = "\n".join(color_lines)
        return plain, colored

    # ---- Braille dot-matrix rendering ----

    def _render_braille(
        self, gray: np.ndarray, rgb: np.ndarray
    ) -> tuple[str, str]:
        """Render using Unicode Braille patterns (2x4 dots per cell).

        The dot-pattern computation is fully vectorized via NumPy.
        """
        h, w = gray.shape
        threshold = self.braille_threshold
        active = gray > threshold  # bright dots on dark background

        # Pad to exact multiples of 4 (rows) and 2 (cols) for clean tiling
        pad_h = (4 - h % 4) % 4
        pad_w = (2 - w % 2) % 2
        padded = np.pad(active, ((0, pad_h), (0, pad_w)), constant_values=False)
        ph, pw = padded.shape
        out_h, out_w = ph // 4, pw // 2

        # Vectorized dot computation — one slice per dot position
        dots = np.zeros((out_h, out_w), dtype=np.int32)
        for dy, dx, bit in _DOT_MAP:
            dots += padded[dy::4, dx::2].astype(np.int32) * bit

        # Convert dot integers to Braille characters
        to_braille = np.vectorize(lambda d: chr(_BRAILLE_BASE + d))
        braille_matrix = to_braille(dots)
        plain_lines = ["".join(row) for row in braille_matrix]

        has_color = self.color_mode != "none"
        if not has_color:
            plain = "\n".join(plain_lines)
            return plain, plain

        # Color path: compute average RGB per 2x4 block
        pad_rgb = np.pad(rgb, ((0, pad_h), (0, pad_w), (0, 0)), constant_values=0)
        # Reshape into (out_h, 4, out_w, 2, 3) then average over the cell
        blocks = pad_rgb.reshape(out_h, 4, out_w, 2, 3)
        avg_colors = blocks.mean(axis=(1, 3)).astype(int)  # (out_h, out_w, 3)

        color_lines: list[str] = []
        for y in range(out_h):
            parts: list[str] = []
            prev_code = ""
            for x in range(out_w):
                r, g, b = int(avg_colors[y, x, 0]), int(avg_colors[y, x, 1]), int(avg_colors[y, x, 2])
                code = fg(r, g, b, self.color_mode)
                if code != prev_code:
                    parts.append(code)
                    prev_code = code
                parts.append(braille_matrix[y, x])
            parts.append(RESET)
            color_lines.append("".join(parts))

        plain = "\n".join(plain_lines)
        colored = "\n".join(color_lines)
        return plain, colored


# ---------------------------------------------------------------------------
# Export helpers
# ---------------------------------------------------------------------------

def save_as_txt(result: AsciiResult, path: str) -> None:
    """Save the plain-text ASCII art to a file."""
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(result.plain_text)


def save_as_html(result: AsciiResult, path: str,
                 font_size: int | None = None) -> None:
    """Save the ASCII art as a styled HTML document.

    Converts ANSI color codes to inline CSS ``<span>`` styles so the
    result can be viewed in any browser.

    *font_size* defaults to a value computed from the output width so
    that wide renders don't overflow the viewport.
    """
    if font_size is None:
        # Scale down for wide outputs, up for narrow ones
        font_size = max(4, min(14, 900 // max(result.width, 1)))

    text = result.colored_text or result.plain_text

    html_parts = [
        "<!DOCTYPE html>\n<html lang='en'>\n<head>\n",
        "<meta charset='utf-8'>\n",
        "<title>ASCII Art</title>\n",
        "<style>\n",
        "  body { background: #0d1117; display: flex; justify-content: center; padding: 2rem; }\n",
        "  pre  { font-family: 'Cascadia Code','Fira Code','Consolas', monospace;\n",
        f"         font-size: {font_size}px; line-height: 1.1; letter-spacing: 1px; }}\n",
        "</style>\n</head>\n<body>\n<pre>\n",
    ]

    active_span = False
    i = 0
    while i < len(text):
        if text[i] == "\033" and i + 1 < len(text) and text[i + 1] == "[":
            # Parse ANSI escape
            j = i + 2
            while j < len(text) and text[j] not in "mHJK":
                j += 1
            code = text[i + 2: j]
            if j < len(text) and text[j] == "m":
                if code == "0" or code == "":
                    if active_span:
                        html_parts.append("</span>")
                        active_span = False
                elif code.startswith("38;2;") or code.startswith("38;5;"):
                    if active_span:
                        html_parts.append("</span>")
                        
                    if code.startswith("38;2;"):
                        parts = code.split(";")
                        if len(parts) == 5:
                            r, g, b = parts[2], parts[3], parts[4]
                            html_parts.append(
                                f"<span style='color:rgb({r},{g},{b})'>"
                            )
                            active_span = True
                    elif code.startswith("38;5;"):
                        idx = int(code.split(";")[2])
                        r, g, b = _ansi256_to_rgb(idx)
                        html_parts.append(
                            f"<span style='color:rgb({r},{g},{b})'>"
                        )
                        active_span = True
            i = j + 1
        elif text[i] == "<":
            html_parts.append("&lt;")
            i += 1
        elif text[i] == ">":
            html_parts.append("&gt;")
            i += 1
        elif text[i] == "&":
            html_parts.append("&amp;")
            i += 1
        else:
            html_parts.append(text[i])
            i += 1

    html_parts.append("\n</pre>\n</body>\n</html>")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("".join(html_parts))


def save_as_png(result: AsciiResult, path: str,
                font_size: int = 14, bg_color: str = "#0d1117",
                fg_color: str = "#c9d1d9") -> None:
    """Render the plain-text ASCII art into a PNG image.

    Uses Pillow's text drawing with a monospace font.
    """
    lines = result.plain_text.splitlines()
    try:
        font = ImageFont.truetype("consola.ttf", font_size)
    except OSError:
        try:
            font = ImageFont.truetype("cour.ttf", font_size)
        except OSError:
            font = ImageFont.load_default()

    # Estimate character dimensions
    bbox = font.getbbox("M")
    char_w = bbox[2] - bbox[0]
    char_h = int((bbox[3] - bbox[1]) * 1.25)

    img_w = char_w * (max(len(l) for l in lines) if lines else 1) + 40
    img_h = char_h * len(lines) + 40

    img = Image.new("RGB", (img_w, img_h), bg_color)
    draw = ImageDraw.Draw(img)

    y = 20
    for line in lines:
        draw.text((20, y), line, fill=fg_color, font=font)
        y += char_h

    img.save(path)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _ansi256_to_rgb(idx: int) -> tuple[int, int, int]:
    """Convert an ANSI-256 color index back to approximate RGB."""
    if idx < 16:
        # Standard colors (approximate)
        basic = [
            (0, 0, 0), (128, 0, 0), (0, 128, 0), (128, 128, 0),
            (0, 0, 128), (128, 0, 128), (0, 128, 128), (192, 192, 192),
            (128, 128, 128), (255, 0, 0), (0, 255, 0), (255, 255, 0),
            (0, 0, 255), (255, 0, 255), (0, 255, 255), (255, 255, 255),
        ]
        return basic[idx]
    if idx < 232:
        idx -= 16
        b = (idx % 6) * 51
        g = ((idx // 6) % 6) * 51
        r = (idx // 36) * 51
        return (r, g, b)
    # Grayscale
    v = (idx - 232) * 10 + 8
    return (v, v, v)
